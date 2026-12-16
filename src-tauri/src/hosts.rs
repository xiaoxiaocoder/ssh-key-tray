//! Host ↔ private key mapping.
//!
//! Two sources are merged: `Host` / `IdentityFile` pairs found in
//! `~/.ssh/config`, and the small JSON mapping file
//! (`~/.ssh_key_tray_hosts.json`) maintained by the "add host" action.
//! Selecting a key for a host rewrites `IdentityFile` **and**
//! `IdentitiesOnly yes` inside the host's block, keeping a backup first.

use serde::Serialize;
use std::fs;
use std::net::{Ipv4Addr, Ipv6Addr};
use std::path::{Path, PathBuf};
use std::str::FromStr;

pub const BACKUP_SUFFIX: &str = ".ssh-key-tray.bak";
const TEMP_SUFFIX: &str = ".ssh-key-tray.tmp";

/// Longest legal DNS name in presentation form.
const MAX_HOST_LEN: usize = 253;
const MAX_LABEL_LEN: usize = 63;

#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct HostInfo {
    pub host: String,
    pub key_path: String,
    pub key_name: String,
    /// `config` (derived from ~/.ssh/config) or `mapping` (added in the app).
    pub source: String,
}

struct Block {
    start: usize,
    end: usize,
    patterns: Vec<String>,
}

pub fn config_path(ssh_dir: &Path) -> PathBuf {
    ssh_dir.join("config")
}

pub fn valid_host(host: &str) -> bool {
    let host = host.trim();
    !host.is_empty()
        && host
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | ':' | '-'))
}

fn is_wildcard(pattern: &str) -> bool {
    pattern.contains('*') || pattern.contains('?')
}

/// Case-insensitive `*` / `?` glob matching, mirroring `fnmatchcase`.
pub fn wildcard_match(pattern: &str, text: &str) -> bool {
    let pattern: Vec<char> = pattern.to_lowercase().chars().collect();
    let text: Vec<char> = text.to_lowercase().chars().collect();

    // Iterative matcher with backtracking for `*`.
    let (mut p, mut t) = (0usize, 0usize);
    let mut star: Option<(usize, usize)> = None;

    while t < text.len() {
        if p < pattern.len() && (pattern[p] == '?' || pattern[p] == text[t]) {
            p += 1;
            t += 1;
        } else if p < pattern.len() && pattern[p] == '*' {
            star = Some((p, t));
            p += 1;
        } else if let Some((star_p, star_t)) = star {
            p = star_p + 1;
            t = star_t + 1;
            star = Some((star_p, star_t + 1));
        } else {
            return false;
        }
    }
    while p < pattern.len() && pattern[p] == '*' {
        p += 1;
    }
    p == pattern.len()
}

fn to_lines(text: &str) -> Vec<String> {
    text.lines().map(str::to_string).collect()
}

fn join_lines(lines: &[String]) -> String {
    format!("{}\n", lines.join("\n").trim_end())
}

fn leading_whitespace(line: &str) -> String {
    line.chars().take_while(|c| c.is_whitespace()).collect()
}

/// `(host_line_index, block_end_index, patterns)` for every `Host` block.
fn split_blocks(lines: &[String]) -> Vec<Block> {
    let mut blocks = Vec::new();
    for (index, line) in lines.iter().enumerate() {
        let stripped = line.trim();
        if !(stripped.to_lowercase().starts_with("host ")
            && stripped.split_whitespace().count() > 1)
        {
            continue;
        }
        let patterns: Vec<String> = stripped
            .split_whitespace()
            .skip(1)
            .map(str::to_string)
            .collect();

        let mut end = index + 1;
        while end < lines.len() {
            let following = lines[end].trim();
            if following.is_empty() || following.starts_with('#') {
                end += 1;
                continue;
            }
            // A new top-level keyword (no leading whitespace) ends the block.
            if !lines[end].starts_with(|c: char| c.is_whitespace()) {
                break;
            }
            end += 1;
        }
        blocks.push(Block {
            start: index,
            end,
            patterns,
        });
    }
    blocks
}

/// `Host` / `IdentityFile` pairs declared in an OpenSSH config text.
pub fn parse_config_text(text: &str) -> Vec<(String, String)> {
    let lines = to_lines(text);
    let mut entries: Vec<(String, String)> = Vec::new();
    let mut seen: Vec<String> = Vec::new();

    for block in split_blocks(&lines) {
        let identity = lines[block.start + 1..block.end]
            .iter()
            .map(|line| line.trim())
            .find(|line| line.to_lowercase().starts_with("identityfile "))
            .map(|line| {
                line.split_once(' ')
                    .map(|(_, value)| value.trim())
                    .unwrap_or("")
            })
            .map(|value| crate::paths::expand(value).to_string_lossy().to_string());
        let Some(identity) = identity else {
            continue;
        };
        for pattern in &block.patterns {
            // Wildcard patterns would create meaningless selectable entries.
            if is_wildcard(pattern) {
                continue;
            }
            let key = pattern.to_lowercase();
            if seen.contains(&key) {
                continue;
            }
            seen.push(key);
            entries.push((pattern.clone(), identity.clone()));
        }
    }
    entries
}

pub fn read_config(ssh_dir: &Path) -> String {
    fs::read_to_string(config_path(ssh_dir)).unwrap_or_default()
}

/// Custom `host -> private key` pairs (sorted by host).
pub fn load_mappings(path: &Path) -> Vec<(String, String)> {
    let Ok(text) = fs::read_to_string(path) else {
        return Vec::new();
    };
    let Ok(serde_json::Value::Object(map)) = serde_json::from_str::<serde_json::Value>(&text)
    else {
        return Vec::new();
    };
    map.iter()
        .filter(|(host, _)| !host.trim().is_empty())
        .filter_map(|(host, value)| {
            value.as_str().map(|key| {
                (
                    host.trim().to_string(),
                    crate::paths::expand(key).to_string_lossy().to_string(),
                )
            })
        })
        .collect()
}

fn save_mappings(pairs: &[(String, String)], path: &Path) -> Result<(), String> {
    let mut map = serde_json::Map::new();
    for (host, key) in pairs {
        map.insert(host.clone(), serde_json::Value::String(key.clone()));
    }
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    let text = serde_json::to_string_pretty(&serde_json::Value::Object(map))
        .map_err(|error| crate::i18n::t_with("err_mapping_save", &error.to_string()))?;
    fs::write(path, text)
        .map_err(|error| crate::i18n::t_with("err_mapping_save", &error.to_string()))
}

pub fn add_mapping(host: &str, key_path: &str, path: &Path) -> Result<(), String> {
    let host = host.trim();
    if !valid_host(host) {
        return Err(crate::i18n::t("err_invalid_host"));
    }
    if key_path.trim().is_empty() {
        return Err(crate::i18n::t("err_key_required"));
    }
    let mut pairs = load_mappings(path);
    pairs.retain(|(existing, _)| !existing.eq_ignore_ascii_case(host));
    pairs.push((
        host.to_string(),
        crate::paths::expand(key_path).to_string_lossy().to_string(),
    ));
    pairs.sort_by(|a, b| a.0.cmp(&b.0));
    save_mappings(&pairs, path)
}

pub fn remove_mapping(host: &str, path: &Path) -> Result<(), String> {
    let mut pairs = load_mappings(path);
    let before = pairs.len();
    pairs.retain(|(existing, _)| !existing.eq_ignore_ascii_case(host.trim()));
    if pairs.len() == before {
        return Err(crate::i18n::t("err_mapping_missing"));
    }
    save_mappings(&pairs, path)
}

/// Config entries plus custom mappings; custom entries win on conflicts.
pub fn merge_hosts(ssh_dir: &Path, mapping_path: &Path) -> Vec<HostInfo> {
    let mut entries: Vec<(String, String, String)> = parse_config_text(&read_config(ssh_dir))
        .into_iter()
        .map(|(host, key)| (host, key, "config".to_string()))
        .collect();

    for (host, key) in load_mappings(mapping_path) {
        entries.retain(|(existing, _, _)| !existing.eq_ignore_ascii_case(&host));
        entries.push((host, key, "mapping".to_string()));
    }

    entries.sort_by_key(|entry| entry.0.to_lowercase());
    entries
        .into_iter()
        .map(|(host, key_path, source)| {
            let key_name = Path::new(&key_path)
                .file_name()
                .map(|name| name.to_string_lossy().to_string())
                .unwrap_or_else(|| key_path.clone());
            HostInfo {
                host,
                key_path,
                key_name,
                source,
            }
        })
        .collect()
}

/// Characters that would make the value mean something else in an OpenSSH
/// config (`user@host`, paths, quoting, comments, …) or inject new directives.
const FORBIDDEN: [char; 21] = [
    '@', '/', '\\', '#', '"', '\'', '`', '$', '&', '|', ';', '=', ',', '<', '>', '(', ')', '[',
    ']', '{', '}',
];

/// Checks that a value can be used as an OpenSSH `Host` pattern.
///
/// Returns the trimmed host on success, otherwise the i18n key describing the
/// problem. Everything returned here is written verbatim into `~/.ssh/config`,
/// so the rules are deliberately strict: no whitespace (would start a new
/// directive), no wildcards (a `Host *` pattern would capture every host).
///
/// Kept in sync with `validateHost` in `ui/components/AddHostDialog.vue`.
pub fn validate_host(value: &str) -> Result<String, &'static str> {
    let host = value.trim();
    if host.is_empty() {
        return Err("err_host_empty");
    }
    if host.chars().any(|c| c.is_whitespace() || c.is_control()) {
        return Err("err_host_chars");
    }
    if host.contains(['*', '?', '!']) {
        return Err("err_host_wildcard");
    }
    if host.contains(FORBIDDEN) {
        return Err("err_host_no_port");
    }
    if host.len() > MAX_HOST_LEN + 1 {
        return Err("err_host_too_long");
    }

    // A single trailing dot marks a fully qualified name.
    let body = host.strip_suffix('.').unwrap_or(host);
    if body.is_empty() || body.len() > MAX_HOST_LEN {
        return Err("err_host_too_long");
    }

    if body.contains(':') {
        return match ipv6_addr(body) {
            true => Ok(host.to_string()),
            // `host:22` lands here: a port is not part of a Host pattern.
            false => Err("err_host_no_port"),
        };
    }
    if body
        .split('.')
        .all(|part| part.chars().all(|c| c.is_ascii_digit()))
    {
        return match Ipv4Addr::from_str(body) {
            Ok(_) => Ok(host.to_string()),
            Err(_) => Err("err_invalid_host"),
        };
    }
    if is_dns_name(body) {
        Ok(host.to_string())
    } else {
        Err("err_invalid_host")
    }
}

/// IPv6 literal, optionally with a `%zone` suffix (`fe80::1%eth0`).
fn ipv6_addr(value: &str) -> bool {
    let address = value.split('%').next().unwrap_or(value);
    address.contains(':') && Ipv6Addr::from_str(address).is_ok()
}

/// DNS name or plain host alias: dot-separated labels of 1–63 characters.
/// Underscores are allowed because internal hosts and user-defined aliases
/// commonly use them even though DNS does not.
fn is_dns_name(value: &str) -> bool {
    value.split('.').all(|label| {
        !label.is_empty()
            && label.len() <= MAX_LABEL_LEN
            && !label.starts_with('-')
            && !label.ends_with('-')
            && label
                .chars()
                .all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_')
    })
}

/// Format a private-key path the way OpenSSH expects it: forward slashes and
/// quotes around values that contain spaces.
fn format_identity_path(key_path: &str) -> String {
    let normalized = crate::paths::expand(key_path)
        .to_string_lossy()
        .replace('\\', "/");
    if normalized.contains(' ') {
        format!("\"{normalized}\"")
    } else {
        normalized
    }
}

fn ensure_identity_lines(lines: &mut Vec<String>, start: usize, end: usize, key_path: &str) {
    let indent = format!("{}    ", leading_whitespace(&lines[start]));
    let identity_line = format!("{indent}IdentityFile {}", format_identity_path(key_path));
    let only_line = format!("{indent}IdentitiesOnly yes");

    let body: Vec<String> = lines[start + 1..end].to_vec();
    let mut new_body: Vec<String> = Vec::with_capacity(body.len() + 2);
    let mut identity_done = false;
    let mut only_done = false;

    for line in body {
        let stripped = line.trim().to_lowercase();
        if stripped.starts_with("identityfile ") {
            // Exactly one IdentityFile: extra ones are still offered by ssh
            // and can cause "too many authentication failures".
            if !identity_done {
                new_body.push(identity_line.clone());
                identity_done = true;
            }
            continue;
        }
        if stripped.starts_with("identitiesonly ") {
            if !only_done {
                new_body.push(only_line.clone());
                only_done = true;
            }
            continue;
        }
        new_body.push(line);
    }

    if !identity_done {
        new_body.insert(0, identity_line.clone());
    }
    if !only_done {
        let index = new_body
            .iter()
            .position(|line| *line == identity_line)
            .map(|index| index + 1)
            .unwrap_or(0);
        new_body.insert(index, only_line);
    }

    lines.splice(start + 1..end, new_body);
}

fn update_config_text(text: &str, host: &str, key_path: &str) -> String {
    let mut lines = to_lines(text);
    let blocks = split_blocks(&lines);
    let mut wildcard_insert_at: Option<usize> = None;

    for block in &blocks {
        let concrete = block
            .patterns
            .iter()
            .filter(|pattern| !is_wildcard(pattern));
        if concrete
            .clone()
            .any(|pattern| wildcard_match(pattern, host))
        {
            // Wildcard blocks (`Host *`) apply to every host; never rewrite them.
            ensure_identity_lines(&mut lines, block.start, block.end, key_path);
            return join_lines(&lines);
        }
        if wildcard_insert_at.is_none()
            && block
                .patterns
                .iter()
                .any(|pattern| is_wildcard(pattern) && wildcard_match(pattern, host))
        {
            wildcard_insert_at = Some(block.start);
        }
    }

    let new_block = vec![
        format!("Host {host}"),
        format!("    IdentityFile {}", format_identity_path(key_path)),
        "    IdentitiesOnly yes".to_string(),
        String::new(),
    ];

    match wildcard_insert_at {
        Some(at) => {
            for (offset, line) in new_block.into_iter().enumerate() {
                lines.insert(at + offset, line);
            }
        }
        None => {
            if lines
                .last()
                .map(|line| !line.trim().is_empty())
                .unwrap_or(false)
            {
                lines.push(String::new());
            }
            lines.extend(new_block);
        }
    }
    join_lines(&lines)
}

fn sibling(path: &Path, suffix: &str) -> PathBuf {
    let name = path
        .file_name()
        .map(|name| name.to_string_lossy().to_string())
        .unwrap_or_else(|| "config".to_string());
    path.with_file_name(format!("{name}{suffix}"))
}

fn write_config_atomically(target: &Path, original: &str, updated: &str) -> Result<(), String> {
    if !original.is_empty() && original != updated {
        let _ = fs::write(sibling(target, BACKUP_SUFFIX), original);
    }
    let temp = sibling(target, TEMP_SUFFIX);
    fs::write(&temp, updated)
        .map_err(|error| crate::i18n::t_with("err_config_update", &error.to_string()))?;
    fs::rename(&temp, target)
        .map_err(|error| crate::i18n::t_with("err_config_update", &error.to_string()))?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = fs::set_permissions(target, fs::Permissions::from_mode(0o600));
    }
    Ok(())
}

pub fn set_identity_file(host: &str, key_path: &str, ssh_dir: &Path) -> Result<(), String> {
    let host = host.trim();
    if !valid_host(host) {
        return Err(crate::i18n::t("err_invalid_host"));
    }
    let target = config_path(ssh_dir);
    if let Some(parent) = target.parent() {
        fs::create_dir_all(parent)
            .map_err(|error| crate::i18n::t_with("err_config_update", &error.to_string()))?;
    }
    let original = fs::read_to_string(&target).unwrap_or_default();
    let updated = update_config_text(&original, host, key_path);
    write_config_atomically(&target, &original, &updated)
}

pub fn remove_identity_file(host: &str, ssh_dir: &Path) -> Result<(), String> {
    let target = config_path(ssh_dir);
    if !target.exists() {
        return Ok(());
    }
    let original = fs::read_to_string(&target).unwrap_or_default();
    let mut lines = to_lines(&original);
    let mut changed = false;

    let blocks = split_blocks(&lines);
    for block in blocks.iter().rev() {
        let concrete = block
            .patterns
            .iter()
            .filter(|pattern| !is_wildcard(pattern));
        if !concrete
            .clone()
            .any(|pattern| wildcard_match(pattern, host))
        {
            continue;
        }
        let body: Vec<String> = lines[block.start + 1..block.end]
            .iter()
            .filter(|line| {
                let stripped = line.trim().to_lowercase();
                !(stripped.starts_with("identityfile ") || stripped.starts_with("identitiesonly "))
            })
            .cloned()
            .collect();
        if body.len() != block.end - block.start - 1 {
            lines.splice(block.start + 1..block.end, body);
            changed = true;
        }
    }

    if !changed {
        return Ok(());
    }
    let updated = join_lines(&lines);
    write_config_atomically(&target, &original, &updated)
}

// --- Key deletion helpers -------------------------------------------------

/// Expanded, forward-slashed path used to compare two key locations.
fn normalized_path(value: &str) -> String {
    let expanded = crate::paths::expand(value.trim().trim_matches('"'))
        .to_string_lossy()
        .replace('\\', "/");
    if cfg!(windows) {
        expanded.to_lowercase()
    } else {
        expanded
    }
}

/// Normalized path of an `IdentityFile …` line, `None` for other keywords.
fn identity_path_of(line: &str) -> Option<String> {
    let stripped = line.trim();
    if !stripped.to_lowercase().starts_with("identityfile ") {
        return None;
    }
    stripped
        .split_once(char::is_whitespace)
        .map(|(_, value)| normalized_path(value))
}

/// Drop every `IdentityFile` pointing at `key_path` (together with the paired
/// `IdentitiesOnly yes`), and remove blocks that end up empty.
///
/// Returns the number of `Host` blocks that referenced the key.
pub fn remove_key_references(key_path: &Path, ssh_dir: &Path) -> Result<usize, String> {
    let target = config_path(ssh_dir);
    if !target.exists() {
        return Ok(0);
    }
    let original = fs::read_to_string(&target).unwrap_or_default();
    let wanted = normalized_path(&key_path.to_string_lossy());
    let mut lines = to_lines(&original);
    let mut touched = 0;

    for block in split_blocks(&lines).iter().rev() {
        let body = &lines[block.start + 1..block.end];
        if !body
            .iter()
            .any(|line| identity_path_of(line).as_deref() == Some(wanted.as_str()))
        {
            continue;
        }

        let mut kept: Vec<String> = body
            .iter()
            .filter(|line| identity_path_of(line).as_deref() != Some(wanted.as_str()))
            .cloned()
            .collect();
        // `IdentitiesOnly yes` only existed for the key we are removing.
        if !kept.iter().any(|line| identity_path_of(line).is_some()) {
            kept.retain(|line| line.trim().to_lowercase() != "identitiesonly yes");
        }

        if kept.iter().all(|line| line.trim().is_empty()) {
            lines.drain(block.start..block.end);
        } else {
            lines.splice(block.start + 1..block.end, kept);
        }
        touched += 1;
    }

    if touched == 0 {
        return Ok(0);
    }
    let updated = join_lines(&lines);
    write_config_atomically(&target, &original, &updated)?;
    Ok(touched)
}

/// Forget every `host -> key` mapping that points at `key_path`.
pub fn remove_key_mappings(key_path: &Path, path: &Path) -> Result<usize, String> {
    if !path.exists() {
        return Ok(0);
    }
    let wanted = normalized_path(&key_path.to_string_lossy());
    let mut pairs = load_mappings(path);
    let before = pairs.len();
    pairs.retain(|(_, key)| normalized_path(key) != wanted);
    let removed = before - pairs.len();
    if removed > 0 {
        save_mappings(&pairs, path)?;
    }
    Ok(removed)
}

#[cfg(test)]
mod tests {
    use super::validate_host;

    fn accepted(host: &str) -> bool {
        validate_host(host).is_ok()
    }

    #[test]
    fn accepts_real_hosts() {
        for host in [
            "github.com",
            "codeup.aliyun.com",
            "git.example.co.uk",
            "localhost",
            "build-box",
            "my_server",
            "192.168.1.10",
            "10.0.0.1",
            "github.com.",
            "2001:db8::1",
            "fe80::1%eth0",
            "  github.com  ",
        ] {
            assert!(accepted(host), "{host} should be accepted");
        }
    }

    #[test]
    fn rejects_injections_and_wildcards() {
        for host in [
            "git@github.com",
            "github.com:22",
            "github.com/repo",
            "*.com",
            "?",
            "!",
            "a b",
        ] {
            assert!(!accepted(host), "{host} should be rejected");
        }
        // A line break would let the caller slip extra directives into the file.
        assert!(!accepted("evil.com\nHost *"));
        assert!(!accepted("evil.com\rIdentityFile ~/.ssh/id_rsa"));
        assert_eq!(validate_host("evil.com\nHost *"), Err("err_host_chars"));
    }

    #[test]
    fn rejects_malformed_addresses() {
        for host in [
            "",
            "   ",
            ".",
            "..",
            "-leading.com",
            "trailing-.com",
            "999.1.1.1",
            "1.2.3",
            "2001:db8::zz",
        ] {
            assert!(!accepted(host), "{host:?} should be rejected");
        }
        assert_eq!(validate_host(""), Err("err_host_empty"));
        assert_eq!(validate_host("999.1.1.1"), Err("err_invalid_host"));
        assert_eq!(validate_host("github.com:2222"), Err("err_host_no_port"));
    }

    #[test]
    fn rejects_oversized_names() {
        let long_label = "a".repeat(64);
        assert!(!accepted(&format!("{long_label}.com")));
        let long_name = "abcdefghij".repeat(26);
        assert!(!accepted(&long_name));
        assert_eq!(validate_host(&long_name), Err("err_host_too_long"));
    }
}

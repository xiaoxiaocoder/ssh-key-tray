# Changelog

All notable changes to this project are documented in this file. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- Fixed the "刷新失败: True" notification and host mappings that appeared to
  save successfully but never showed up in the "Hosts & keys" menu. pystray
  requires `checked` to be a callable; a raw boolean raised `ValueError` and
  left the menu stale. Menus are now rebuilt before success is reported.
- Dialogs (generate key / add-remove host mapping) no longer flash and close
  instantly on Windows: Tk now runs on its own thread instead of nested inside
  pystray's Win32 message loop, and the window is no longer made transient of
  a withdrawn root.
- Dialogs are now centered on screen (with a deferred re-center after the
  window manager maps them) instead of appearing in the top-left corner.

### Changed
- The key-generation dialog now explains why Ed25519 is fixed at 256 bits
  (equivalent to RSA-3072 and recommended by GitHub), and shows guidance for
  RSA and ECDSA length options.

### Added
- Generate SSH key pairs from the tray dialog: Ed25519 / RSA / ECDSA, bit
  length, comment, passphrase and filename (requires system `ssh-keygen`).
- Hosts & keys menu: bind a domain/IP/alias to a private key, write
  `IdentityFile` into `~/.ssh/config` (with backup) and copy the public key.
  Hosts are merged from `~/.ssh/config` and a custom
  `~/.ssh_key_tray_hosts.json` mapping maintained in the menu.
- Settings submenu with a start-on-boot checkbox (enabled by default) and a
  language switcher (English default, switchable to 中文).
- Bilingual UI strings and persisted user preferences (`~/.ssh_key_tray.json`).

### Changed
- Repository URLs now point to `xiaoxiaocoder`.
- CHANGELOG and GitHub Release notes are generated automatically from
  conventional commits.

## [1.0.0] - 2026-12-16

### Added
- First packaged release.
- `src/ssh_key_tray/` package refactored from the original single-file
  prototype, preserving all core behavior.
- CLI entry point `ssh-key-tray` plus `python -m ssh_key_tray`.
- PyInstaller build script producing platform- and architecture-tagged
  archives for Windows, macOS and Linux.
- GitHub Actions matrix build with artifact upload and tagged Releases.
- pytest suite covering key scanning, clipboard fallback, icons and menu
  construction.
- English and Chinese README, MIT license, contributing guide.

### Changed
- Tray callbacks use closures to avoid pystray ``MenuItem`` signature issues.
- ``xdg-open`` / ``open`` are invoked without a shell, so paths with spaces
  are handled safely.

[Unreleased]: https://github.com/xiaoxiaocoder/ssh-key-tray/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/xiaoxiaocoder/ssh-key-tray/releases/tag/v1.0.0

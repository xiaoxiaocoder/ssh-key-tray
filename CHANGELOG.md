# Changelog

All notable changes to this project are documented in this file. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- Switching between the Keys, Hosts and Settings panes no longer reloads the
  view: all three stay mounted, so the pane is painted in the same frame
  instead of flashing an empty state while the data arrives.

## [2.0.0] - 2026-12-16

### Changed
- The app is now a Tauri 2 desktop application: a Rust backend (`src-tauri/`)
  with a Vue 3 front end (`ui/`) replaces the Python + pystray + Flet build.
  A real window replaces the tray-only menus, while the tray menu keeps the
  per-key copy shortcuts.
- Settings and host mappings are read from the same
  `~/.ssh_key_tray.json` / `~/.ssh_key_tray_hosts.json` files, so 1.x
  installations keep working without migration.
- Launching the app no longer opens a window: it starts silently in the tray,
  and only one instance runs at a time. Closing the window hides it again.
- Start-on-boot is available from both the tray menu and the settings panel and
  shares one preference.
- CI moved to `.github/workflows/tauri.yml`, which builds Windows (NSIS + MSI),
  macOS (dmg, arm64 + x64) and Linux (deb + AppImage) bundles.

### Added
- SHA256 fingerprints for every public key (`ssh-keygen -lf`).
- Deleting a key pair behind a typed-name confirmation: the private key, the
  `IdentityFile` entries in `~/.ssh/config` and the app's host mappings are
  cleaned up together.
- Window text is selectable, so key names and fingerprints can be copied with
  Ctrl+C.

### Removed
- The Python implementation (`src/ssh_key_tray/`, `tests/`, `scripts/`,
  `pyproject.toml`, `requirements*.txt`, `MANIFEST.in`, `run.py`) and its
  PyInstaller workflow. The 1.x code remains available in git history.

## [Unreleased]

### Fixed
- Fixed the "刷新失败: True" notification and host mappings that appeared to
  save successfully but never showed up in the "Hosts & keys" menu. pystray
  requires `checked` to be a callable; a raw boolean raised `ValueError` and
  left the menu stale. Menus are now rebuilt before success is reported.
- Flet dialogs now show the default key type on open: `Dropdown.value` must
  match an option key, not its display text. Setup errors also close the
  window instead of leaving a blank always-on-top window behind.
- "Add host mapping" now actually configures SSH: it writes `IdentityFile`
  **and** `IdentitiesOnly yes` into `~/.ssh/config`, so `git push` uses the
  selected private key. Previously only a JSON mapping was saved and the
  config stayed untouched until a key was clicked manually. Removing a host
  mapping also removes the directives.
- Dialogs no longer flash at the top-left corner before jumping to the
  centre: they are now Flet native windows that are centered and set
  `always_on_top` for their whole lifetime, and they still run on a dedicated
  thread instead of nested inside pystray's Win32 message loop.

### Changed
- Minimum Python version is now 3.10 (Flet's desktop client requires it);
  the CI test matrix covers 3.10 and 3.13.
- Dialogs are redesigned with Flet (cards, typography, inline validation and
  consistent spacing). Packaging embeds the Flet desktop client so it works
  offline; release archives are larger as a result.
- The key-generation dialog now explains why Ed25519 is fixed at 256 bits
  (equivalent to RSA-3072 and recommended by GitHub), and shows guidance for
  RSA and ECDSA length options.
- Repository URLs now point to `xiaoxiaocoder`.
- CHANGELOG and GitHub Release notes are generated automatically from
  conventional commits.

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

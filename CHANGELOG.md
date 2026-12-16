# Changelog

All notable changes to this project are documented in this file. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.1.0] - 2026-12-16

### Changed
- Releases are now published once, and they carry every platform's installer.
  The matrix jobs of `.github/workflows/tauri.yml` only build and upload
  workflow artifacts; a separate `release` job runs after all of them, gathers
  the Windows (NSIS + MSI), macOS (dmg, arm64 and x64) and Linux (deb +
  AppImage) bundles and creates the GitHub Release. Before, each matrix job
  pushed its own bundles into a shared draft release, which raced with the other
  platforms and could leave a published release with nothing but the source
  archives attached.
- A push to `main` releases the version in `src-tauri/tauri.conf.json` when that
  tag does not exist yet, so bumping the version and pushing is enough. Pushing
  a `vX.Y.Z` tag still releases exactly that tag, and a run that finds the
  installers already attached does nothing.

### Fixed
- `package-lock.json` had stayed on `2.0.0` while `package.json` moved to
  `2.0.1`; both now read `2.1.0`, together with `src-tauri/Cargo.toml`,
  `src-tauri/Cargo.lock` and `src-tauri/tauri.conf.json`.

## [2.0.1] - 2026-12-16

### Fixed
- The Linux CI job failed to build: the helper that adds `CREATE_NO_WINDOW` to
  every `ssh-keygen` call only mutated its `Command` on Windows, so
  `clippy -D warnings` reported an unused `mut` binding on the other platforms.
  Each platform now builds its own `Command`.

### Changed
- CI actions moved to `actions/checkout@v5` and `actions/setup-node@v5`, which
  run on Node 24 instead of the deprecated Node 20 runtime.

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
  shares one preference. It is on by default, and the login item is reconciled
  on every launch so a registration lost to a moved binary or a cleaned
  registry is restored.
- The settings entry sits at the bottom of the sidebar as a full-width row with
  the application name and version inline on its right edge.
- The Keys, Hosts and Settings panes stay mounted, so switching tabs paints in
  the same frame instead of flashing an empty state while data arrives.
- Dev builds write to `src-tauri/target/dev-cli`, which keeps them out of the
  target directory rust-analyzer holds open for proc-macro DLLs (`LNK1104` on
  Windows).
- The default release profile drops LTO and uses 16 codegen units, cutting a
  local release build from ~101 s to ~4 s. Shipped assets keep thin LTO with a
  single codegen unit through `npm run tauri:dist` and the CI workflow.
- CI moved to `.github/workflows/tauri.yml`, which builds Windows (NSIS + MSI),
  macOS (dmg, arm64 + x64) and Linux (deb + AppImage) bundles.

### Added
- SHA256 fingerprints for every public key (`ssh-keygen -lf`).
- Deleting a key pair behind a typed-name confirmation: the private key, the
  `IdentityFile` entries in `~/.ssh/config` and the app's host mappings are
  cleaned up together.
- Window text is selectable, so key names and fingerprints can be copied with
  Ctrl+C.
- The protocol tag hugs the top-left corner of each key card and each key family
  gets its own colour pair for the light and dark themes.
- A protocol dropdown next to the search box filters the list by key type; only
  the types present in the SSH directory are offered, and the tag text itself is
  searchable too.
- Host addresses are validated before they reach `~/.ssh/config`: empty input,
  whitespace, wildcards, `user@`/port/path forms, oversized names and malformed
  IPv4, IPv6 or DNS names are rejected in both the dialog and the backend.
- A bilingual closing line at the bottom of the settings page, in a light grey
  that stays quiet next to the cards.
- The About row links to the source repository on GitHub.

### Fixed
- A host name containing a newline could inject extra directives into the SSH
  config; the address is now validated on both sides of the IPC boundary.
- The "no matching keys" empty state used the search placeholder as its text;
  it has its own string now.

### Removed
- The Python implementation (`src/ssh_key_tray/`, `tests/`, `scripts/`,
  `pyproject.toml`, `requirements*.txt`, `MANIFEST.in`, `run.py`) and its
  PyInstaller workflow. The 1.x code remains available in git history.

## [1.1.0] - 2026-12-16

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

[Unreleased]: https://github.com/xiaoxiaocoder/ssh-key-tray/compare/v2.0.1...HEAD
[2.0.1]: https://github.com/xiaoxiaocoder/ssh-key-tray/releases/tag/v2.0.1
[2.0.0]: https://github.com/xiaoxiaocoder/ssh-key-tray/releases/tag/v2.0.0
[1.0.0]: https://github.com/xiaoxiaocoder/ssh-key-tray/releases/tag/v1.0.0
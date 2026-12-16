# Changelog

All notable changes to this project are documented in this file. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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

[Unreleased]: https://github.com/yourname/ssh-key-tray/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/yourname/ssh-key-tray/releases/tag/v1.0.0

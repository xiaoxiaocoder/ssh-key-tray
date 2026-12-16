# SSH Key Tray

[![Build](https://github.com/yourname/ssh-key-tray/actions/workflows/build.yml/badge.svg)](https://github.com/yourname/ssh-key-tray/actions/workflows/build.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A tiny system-tray application that gives you one-click access to your SSH
public keys. It scans `~/.ssh` for `*.pub` files, lists them in the tray menu
by filename and comment, and copies the selected key to your clipboard.

> **Note for maintainers:** replace `yourname` in the badge and
> `[project.urls]` links with your GitHub username before publishing.

## Features

- Scans `~/.ssh/*.pub` on startup and on demand (Refresh).
- Menu labels show the filename plus the key comment (e.g. `id_ed25519.pub  (me@laptop)`).
- Click any key to copy its full contents to the clipboard.
- Clipboard works via `pyperclip` with a `tkinter` fallback.
- Cross-platform: Windows, macOS and Linux.
- Tray icon is generated in memory — no external image assets required.
- Ships as a single executable / `.app` bundle with no Python install needed.

## Installation

### From a release (recommended)

Download the archive for your OS and architecture from the
[Releases](https://github.com/yourname/ssh-key-tray/releases) page, extract it,
and run the binary:

| Platform | Archive | Binary |
| --- | --- | --- |
| Windows | `.zip` | `ssh-key-tray-vX.Y.Z-windows-<arch>.exe` |
| macOS | `.zip` | `ssh-key-tray-vX.Y.Z-macos-<arch>.app` |
| Linux | `.tar.gz` | `ssh-key-tray-vX.Y.Z-linux-<arch>` |

`<arch>` is `x86_64` or `arm64`.

### From source

Requires Python 3.9 or newer.

```bash
git clone https://github.com/yourname/ssh-key-tray.git
cd ssh-key-tray
python -m pip install -e ".[dev]"
ssh-key-tray          # or: python -m ssh_key_tray
```

For a quick run without installing:

```bash
python run.py
```

## Usage

Once started, an icon appears in your system tray. Click it to:

- **Select a key** — copies the full public key to the clipboard.
- **刷新列表 (Refresh)** — rescans `~/.ssh` and rebuilds the menu.
- **打开 .ssh 目录 (Open .ssh folder)** — opens `~/.ssh` in your file manager.
- **退出 (Quit)** — stops the application.

A desktop notification confirms each copy operation.

Optional CLI flags:

```bash
ssh-key-tray --version            # print version and exit
ssh-key-tray --ssh-dir /path/to/keys   # scan a custom directory
```

## Platform notes

- **Windows / macOS** — no extra dependencies. On macOS the app is a
  menu-bar-only `.app` (no Dock icon).
- **Linux** — a tray implementation based on AppIndicator is required at
  runtime. On Debian/Ubuntu install:

  ```bash
  sudo apt-get install libayatana-appindicator3-1 gir1.2-ayatanaappindicator3-0.1
  ```

  Other distributions need the equivalent `libappindicator` / GTK typelib
  packages. Alternatively use the source install with a full desktop session
  so `pystray` can select an available backend.

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Build a distributable archive for the current platform:

```bash
python scripts/build.py
# artifacts land in dist/, named ssh-key-tray-v<version>-<os>-<arch>.<ext>
```

Bump the version (updates `src/ssh_key_tray/__init__.py` and `CHANGELOG.md`):

```bash
python scripts/bump_version.py patch     # or minor / major / 1.2.3
git add -A && git commit -m "chore: bump version"
git tag v1.0.1 && git push --follow-tags
```

Pushing a `v*` tag triggers the GitHub Actions matrix build, which runs the
tests on Windows/macOS/Linux and attaches the archives to a GitHub Release.

## Project layout

```
.
├── src/ssh_key_tray/      # application package (core, icons, app, cli)
├── tests/                 # pytest suite (headless-friendly)
├── scripts/               # build.py, bump_version.py
├── .github/workflows/     # CI + matrix build/release
├── run.py                 # convenience launcher from a source checkout
└── pyproject.toml         # metadata, dependencies, version, entry point
```

## License

[MIT](LICENSE)

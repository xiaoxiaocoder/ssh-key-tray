# SSH Key Tray

[![Build](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/build.yml/badge.svg)](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/build.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> **2.0 is a Tauri + Vue 3 rewrite.** The app now ships as a Tauri 2 desktop app with a
> Rust backend and a Vue 3 front end — see [TAURI.md](TAURI.md). The Python
> implementation documented below still lives in `src/ssh_key_tray/` and keeps working.

A tiny system-tray application that gives you one-click access to your SSH
public keys. It scans `~/.ssh` for `*.pub` files, lists them in the tray menu
by filename and comment, and copies the selected key to your clipboard.

## Features

- Scans `~/.ssh/*.pub` on startup and on demand (Refresh).
- Menu labels show the filename plus the key comment (e.g. `id_ed25519.pub  (me@laptop)`).
- Click any key to copy its full contents to the clipboard.
- Clipboard works via `pyperclip` with a `tkinter` fallback.
- **Generate keys** from the tray: choose Ed25519 / RSA / ECDSA, bit length,
  comment, passphrase and filename in a modern, always-on-top Flet dialog;
  `ssh-keygen` does the work.
- **Hosts & keys**: select a private key for a domain / IP / alias. Both
  **Add host mapping...** and clicking a key write `IdentityFile` **and**
  `IdentitiesOnly yes` into `~/.ssh/config` (keeping a backup), so `git push`
  uses exactly that private key. Hosts come from `~/.ssh/config` plus an
  optional `~/.ssh_key_tray_hosts.json` mapping you can edit from the menu.
- Cross-platform: Windows, macOS and Linux.
- Tray icon is generated in memory — no external image assets required.
- Ships as a single executable / `.app` bundle with no Python install needed.

## Installation

### From a release (recommended)

Download the archive for your OS and architecture from the
[Releases](https://github.com/xiaoxiaocoder/ssh-key-tray/releases) page, extract it,
and run the binary:

| Platform | Archive | Binary |
| --- | --- | --- |
| Windows | `.zip` | `ssh-key-tray-vX.Y.Z-windows-<arch>.exe` |
| macOS | `.zip` | `ssh-key-tray-vX.Y.Z-macos-<arch>.app` |
| Linux | `.tar.gz` | `ssh-key-tray-vX.Y.Z-linux-<arch>` |

`<arch>` is `x86_64` or `arm64`.

### From source

Requires Python 3.10 or newer.

```bash
git clone https://github.com/xiaoxiaocoder/ssh-key-tray.git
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
- **Generate key...** — opens a dialog to pick the algorithm (Ed25519, RSA,
  ECDSA), bit length, comment, passphrase and filename. The pair is written to
  `~/.ssh` and the menu refreshes automatically. Requires `ssh-keygen` on
  `PATH` (Windows 10+ ships it as OpenSSH Client; otherwise install OpenSSH).
  Note: Ed25519 keys are **always 256-bit** (the algorithm fixes the length and
  `ssh-keygen` rejects `-b` for it). This is not weaker than RSA-2048 — it is
  roughly equivalent to RSA-3072 and is GitHub's recommended key type; choose
  RSA if you specifically need a configurable bit length.
- **Hosts & keys** — hover to see configured hosts. Each host expands to the
  private keys in `~/.ssh` that have a matching `.pub`; the current
  `IdentityFile` is marked. Selecting one updates that host's `IdentityFile`
  in `~/.ssh/config` (a `.ssh-key-tray.bak` backup is kept) and copies its
  public key to the clipboard — handy for pasting into a server's
  `authorized_keys`. Use **Add host mapping...** to bind a domain/IP/alias to
  a private key (stored in `~/.ssh_key_tray_hosts.json` **and** applied to
  `~/.ssh/config` immediately), and **Remove host mapping...** to undo it.
  Config-derived hosts cannot be removed here; edit `~/.ssh/config` for those.

  `IdentityFile` alone is a hint — ssh may still offer other keys from
  ssh-agent. The app therefore also writes `IdentitiesOnly yes`, which forces
  ssh (and thus `git push`) to use only the selected key. The git remote must
  use that host name, e.g. `git@github.com:owner/repo.git` for `github.com`.
  Verify the effective configuration with:

  ```bash
  ssh -G github.com | grep -E '^(identityfile|identitiesonly) '
  ```
- **Refresh list** — rescans `~/.ssh` and rebuilds the menu.
- **Open .ssh folder** — opens `~/.ssh` in your file manager.
- **Settings** — hover to reveal:
  - **Start on boot** — a checkbox (enabled by default) that registers the app
    to launch at login. On Windows it writes the user `Run` registry key; on
    macOS a LaunchAgent plist; on Linux a freedesktop autostart `.desktop` file.
  - **Language** — switch between English (default) and 中文. The menu updates
    immediately and the choice is remembered.
- **Quit** — stops the application.

Preferences are stored in `~/.ssh_key_tray.json`. A desktop notification
confirms copy and settings changes.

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
  so `pystray` can select an available backend. The Flet dialogs additionally
  need the GTK/GL libraries required by the bundled Flet desktop client.
- **First dialog launch** — the bundled Flet client is unpacked once into
  `~/.flet/client/` (about 100 MB). No network access is required.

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

The build embeds Flet's desktop client (~43 MB archive on Windows) so the
dialogs work offline after installation. The client is downloaded once into
`.build/flet_client/` during the build; CI does this per platform. On first
launch the app unpacks it into `~/.flet/client/`, so the archive is larger than
a plain PyInstaller one-file build.

Bump the version (updates `src/ssh_key_tray/__init__.py` and auto-generates the
`CHANGELOG.md` section from your commits):

```bash
python scripts/bump_version.py patch     # or minor / major / 1.2.3
git add -A && git commit -m "chore: bump version"
git tag v1.0.1 && git push --follow-tags
```

Use [Conventional Commits](https://www.conventionalcommits.org/) for commit
messages so the generated changelog and release notes are categorized
correctly:

| Prefix | Section in changelog / release notes |
| --- | --- |
| `feat:` | 新增 (Added) |
| `fix:` | 修复 (Fixed) |
| `perf:`, `refactor:` | 优化 (Improved) |
| `docs:` | 文档 (Docs) |
| `chore:`, `ci:`, `test:` ... | 其他 (Other, omitted from release notes) |

Pushing a `v*` tag triggers the GitHub Actions matrix build, which runs the
tests on Windows/macOS/Linux, generates categorized release notes from the git
history, and attaches the archives to a GitHub Release.

## Project layout

```
.
├── src/ssh_key_tray/      # application package (core, icons, app, cli,
│                          #   settings, i18n, keygen, hosts, dialogs,
│                          #   platform_utils)
├── tests/                 # pytest suite (headless-friendly)
├── scripts/               # build.py, bump_version.py, changelog.py
├── .github/workflows/     # CI + matrix build/release
├── run.py                 # convenience launcher from a source checkout
└── pyproject.toml         # metadata, dependencies, version, entry point
```

## License

[MIT](LICENSE)

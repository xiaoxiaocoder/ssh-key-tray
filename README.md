# SSH Key Tray

[![Tauri build](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/tauri.yml/badge.svg)](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/tauri.yml)
[![Tauri 2](https://img.shields.io/badge/Tauri-2-24C8DB.svg)](https://tauri.app)
[![Vue 3](https://img.shields.io/badge/Vue-3-42b883.svg)](https://vuejs.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A tray-resident SSH key helper. It scans `~/.ssh` for `*.pub` files, lists them
with their comment and SHA256 fingerprint, copies a key with one click, generates
new pairs through `ssh-keygen`, and binds private keys to hosts in `~/.ssh/config`.

Built with **Tauri 2** (Rust backend) and **Vue 3** (front end). See
[TAURI.md](TAURI.md) for the module-by-module breakdown.

## Features

- **Keys page** — every `*.pub` in `~/.ssh` with its algorithm, comment and
  fingerprint (`ssh-keygen -lf`); copy to clipboard, or delete a pair after
  typing its name (the matching private key, the `IdentityFile` entries in
  `~/.ssh/config` and the app's host mappings are removed too).
- **Generate keys** — Ed25519 / RSA / ECDSA, bit length, comment, passphrase and
  filename; written straight into `~/.ssh`.
- **Hosts page** — hosts from `~/.ssh/config` plus the app's own mappings.
  Choosing a key writes `IdentityFile` **and** `IdentitiesOnly yes` (with a
  `config.ssh-key-tray.bak` backup) so `git push` uses exactly that key.
- **Tray menu** — dynamic per-key entries that copy on click, plus *open panel*,
  *refresh*, *open .ssh folder*, a *start on boot* switch and *quit*.
- **Window stays out of the way** — launching the app only puts an icon in the
  tray; a left click (or a second launch) opens the panel, closing it hides it
  back. Only one instance ever runs.
- Chinese and English UI, light and dark themes, text in the window is
  selectable so you can grab a name or fingerprint with Ctrl+C.

## Installation

Download the bundle for your platform from the
[Releases](https://github.com/xiaoxiaocoder/ssh-key-tray/releases) page:

| Platform | Bundle |
| --- | --- |
| Windows | `.msi` or NSIS `.exe` installer |
| macOS | `.dmg` (arm64 and x64) |
| Linux | `.deb` or `.AppImage` |

On first launch the app registers itself for the login item only after you turn
the switch on (tray menu or Settings → Start on boot); login starts are silent
and stay in the tray.

## Development

Requirements: Node 18+, Rust 1.77+, and on Windows the MSVC toolchain plus the
WebView2 runtime (preinstalled on Windows 11). Generating keys needs
`ssh-keygen` (bundled with the Windows 10+ OpenSSH client).

```bash
npm install

npm run tauri:dev      # Vite + cargo dev loop with hot reload
npm run build          # front end only, output in dist-ui/
npm run tauri:build    # release binary, no installer
npm run tauri:bundle   # installers in src-tauri/target/release/bundle/
npm run clean          # drop dist-ui/ and src-tauri/target/
```

Linux build dependencies (Debian/Ubuntu):

```bash
sudo apt-get install libwebkit2gtk-4.1-dev libayatana-appindicator3-dev \
  librsvg2-dev libgtk-3-dev build-essential curl wget file
```

`src-tauri/target/` is cargo's build cache and can grow to gigabytes; it never
ends up in a bundle. Run `npm run clean` to reclaim the space.

## Configuration files

| File | Purpose |
| --- | --- |
| `~/.ssh_key_tray.json` | `language` (`en` / `zh`), `autostart`, optional `ssh_dir` override |
| `~/.ssh_key_tray_hosts.json` | `host -> private key` mappings added in the app |
| `~/.ssh/config` | `IdentityFile` / `IdentitiesOnly yes`, backed up as `config.ssh-key-tray.bak` |

The JSON layout is unchanged from 1.x, so existing settings keep working.

## Project layout

```
.
├── ui/                    # Vue 3 front end (views, components, i18n, styles)
├── src-tauri/             # Rust backend
│   ├── src/main.rs        # plugins, window and tray lifecycle
│   ├── src/tray.rs        # dynamic tray menu
│   ├── src/commands.rs    # IPC commands used by the front end
│   ├── src/{keys,keygen,hosts,settings,paths,i18n,util}.rs
│   └── tauri.conf.json    # window, bundle and CSP configuration
├── index.html, vite.config.ts, tsconfig.json, package.json
├── .github/workflows/tauri.yml
└── TAURI.md               # architecture and migration notes
```

## License

[MIT](LICENSE)
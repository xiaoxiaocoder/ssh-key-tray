# Contributing

Thanks for helping improve SSH Key Tray.

## Forks

If you fork this project, update the repository URLs (`xiaoxiaocoder` in
`README.md`, `README.zh-CN.md`, `TAURI.md`, `src-tauri/Cargo.toml` and
`CHANGELOG.md` compare links) to point at your fork before publishing.

## Development setup

Requirements: Node 18+, Rust 1.77+, and on Windows the MSVC toolchain and the
WebView2 runtime.

```bash
npm install
npm run tauri:dev      # hot-reloading dev build
npm run tauri:build    # release binary used for smoke tests
```

## Code style

- Rust: `cargo fmt` and `cargo clippy -- -D warnings` before pushing; keep the
  code that touches `~/.ssh` free of side effects until the write step.
- Vue: keep the views thin — IPC calls live in `ui/api.ts`, strings in
  `ui/i18n.ts` (both `en` and `zh` must be updated together), styling in
  `ui/style.css`.
- Never write to `~/.ssh/config` without going through `hosts.rs`, which keeps
  the `config.ssh-key-tray.bak` backup and preserves `Host *` blocks.
- Behaviour changes should come with a note in `CHANGELOG.md`.

## Commit and release flow

1. Create a feature branch and open a pull request; CI builds all three
   platforms and uploads the bundles as workflow artifacts.
2. Bump the version in `package.json`, `src-tauri/Cargo.toml` and
   `src-tauri/tauri.conf.json` (they must match).
3. Commit as `chore: release vX.Y.Z` and push to `main` — `tauri.yml` builds
   Windows (NSIS + MSI), macOS (dmg, arm64 and x64) and Linux (deb + AppImage)
   bundles, and once all four jobs pass a `release` job publishes them as the
   GitHub Release for the version in `src-tauri/tauri.conf.json`. Pushing a
   `vX.Y.Z` tag releases that tag instead; either way the installers end up in
   the Releases list.

## Reporting bugs

Please include your OS and architecture, the app version (Settings → Version),
and the steps to reproduce. For SSH config issues, attach the relevant
`Host` block from `~/.ssh/config` with key paths redacted.
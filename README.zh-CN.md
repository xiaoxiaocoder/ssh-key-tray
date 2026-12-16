# SSH Key Tray

[![Tauri build](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/tauri.yml/badge.svg)](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/tauri.yml)
[![Tauri 2](https://img.shields.io/badge/Tauri-2-24C8DB.svg)](https://tauri.app)
[![Vue 3](https://img.shields.io/badge/Vue-3-42b883.svg)](https://vuejs.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

一个常驻系统托盘的 SSH 公钥助手：扫描 `~/.ssh` 下的 `*.pub`，按「文件名 + 注释 + SHA256 指纹」
列出，一键复制公钥、调用 `ssh-keygen` 生成新密钥，并把私钥绑定到 `~/.ssh/config` 里的主机。

基于 **Tauri 2**（Rust 后端）+ **Vue 3**（前端）实现，模块划分见 [TAURI.md](TAURI.md)。

## 功能

- **密钥页**：列出 `~/.ssh` 下所有 `*.pub` 的算法、注释和指纹（`ssh-keygen -lf`）；
  一键复制；删除密钥对需要先输入文件名确认，确认后会一并删除同名私钥、
  `~/.ssh/config` 中引用它的 `IdentityFile` 条目以及应用内的主机映射。
- **生成密钥**：Ed25519 / RSA / ECDSA、密钥长度、注释、密码短语、文件名，直接写入 `~/.ssh`。
- **主机页**：主机来源为 `~/.ssh/config` 与 `~/.ssh_key_tray_hosts.json`。选择私钥后写入
  `IdentityFile` **和** `IdentitiesOnly yes`（保留 `config.ssh-key-tray.bak` 备份），
  确保 `git push` 只使用这把私钥。
- **托盘菜单**：按公钥动态生成、点击即复制，另有「打开面板 / 刷新列表 / 打开 .ssh 目录 /
  开机自启 / 退出」。
- **不碍事**：双击启动只在托盘出现图标；左键单击托盘（或再次运行程序）打开面板，
  关闭窗口只是收回托盘；应用始终单实例运行。
- 中英双语、浅深色主题；窗口内的密钥名、指纹、路径都能用鼠标划选后 Ctrl+C 复制。

## 安装

到 [Releases](https://github.com/xiaoxiaocoder/ssh-key-tray/releases) 下载对应平台的安装包：

| 平台 | 安装包 |
| --- | --- |
| Windows | `.msi` 或 NSIS `.exe` 安装程序 |
| macOS | `.dmg`（arm64 与 x64） |
| Linux | `.deb` 或 `.AppImage` |

开机自启默认关闭：在托盘菜单或「设置 → 开机自启」里打开后才会注册登录项，
登录启动是静默的，只驻留托盘不弹窗。

## 开发

环境要求：Node 18+、Rust 1.77+；Windows 需要 MSVC 工具链和 WebView2 运行时（Win11 自带）。
生成密钥需要 `ssh-keygen`（Windows 10+ 的 OpenSSH 客户端自带）。

```bash
npm install

npm run tauri:dev      # Vite 热更新 + cargo 增量编译
npm run build          # 只构建前端，输出到 dist-ui/
npm run tauri:build    # 编译 release 可执行文件，不生成安装包
npm run tauri:bundle   # 生成安装包，产物在 src-tauri/target/release/bundle/
npm run clean          # 删除 dist-ui/ 与 src-tauri/target/
```

Linux 构建依赖（Debian/Ubuntu）：

```bash
sudo apt-get install libwebkit2gtk-4.1-dev libayatana-appindicator3-dev \
  librsvg2-dev libgtk-3-dev build-essential curl wget file
```

`src-tauri/target/` 是 cargo 的编译缓存，可能涨到数 GB，但不会进入任何安装包；
需要回收空间时执行 `npm run clean`。

## 配置文件

| 文件 | 用途 |
| --- | --- |
| `~/.ssh_key_tray.json` | `language`（`en` / `zh`）、`autostart`、可选的 `ssh_dir` 覆盖 |
| `~/.ssh_key_tray_hosts.json` | 应用内添加的 `host -> 私钥` 映射 |
| `~/.ssh/config` | 写入 `IdentityFile` / `IdentitiesOnly yes`，修改前备份为 `config.ssh-key-tray.bak` |

JSON 结构与 1.x 完全一致，旧配置可以直接沿用。

## 目录结构

```
.
├── ui/                    # Vue 3 前端（视图、组件、i18n、样式）
├── src-tauri/             # Rust 后端
│   ├── src/main.rs        # 插件、窗口与托盘生命周期
│   ├── src/tray.rs        # 动态托盘菜单
│   ├── src/commands.rs    # 前端调用的 IPC 命令
│   ├── src/{keys,keygen,hosts,settings,paths,i18n,util}.rs
│   └── tauri.conf.json    # 窗口、打包与 CSP 配置
├── index.html、vite.config.ts、tsconfig.json、package.json
├── .github/workflows/tauri.yml
└── TAURI.md               # 架构说明与迁移细节
```

## 许可证

[MIT](LICENSE)
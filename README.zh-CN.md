# SSH Key Tray

[![Build](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/build.yml/badge.svg)](https://github.com/xiaoxiaocoder/ssh-key-tray/actions/workflows/build.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> **2.0 已重构为 Tauri + Vue 3。** 现在是一个 Tauri 2 桌面应用：Rust 后端 + Vue 3 前端，
> 详见 [TAURI.md](TAURI.md)。下面这份文档描述的 Python 实现仍保留在 `src/ssh_key_tray/`，
> 可以继续使用。

一个常驻系统托盘的小工具，让你一键访问 SSH 公钥。启动时扫描 `~/.ssh` 下的
`*.pub` 文件，在托盘菜单中按「文件名 + 注释」列出，点击即可将完整公钥复制到剪贴板。

## 功能

- 启动及手动刷新时扫描 `~/.ssh/*.pub`。
- 菜单项同时显示文件名和注释，例如 `id_ed25519.pub  (me@laptop)`。
- 点击任意公钥即可复制完整内容到剪贴板。
- 剪贴板优先使用 `pyperclip`，失败时回退到 `tkinter`。
- **生成密钥**：在现代化、始终置顶的 Flet 弹窗中选择 Ed25519 / RSA / ECDSA、密钥长度、
  注释、密码短语和文件名，由系统 `ssh-keygen` 生成。
- **主机与私钥**：为域名 / IP / 别名选择对应私钥。无论是**添加主机映射**还是点击主机下的
  密钥，都会同时写入 `~/.ssh/config` 的 `IdentityFile` **和** `IdentitiesOnly yes`
  （保留备份），确保 `git push` 只使用这把私钥。主机来源为 `~/.ssh/config` 与可选的
  `~/.ssh_key_tray_hosts.json` 映射文件，可在菜单中维护后者。
- 跨平台：Windows、macOS、Linux。
- 托盘图标由 Pillow 在内存中生成，无需附带图片资源。
- 可打包为单文件可执行程序 / `.app`，最终用户无需安装 Python。

## 安装

### 从 Release 安装（推荐）

到 [Releases](https://github.com/xiaoxiaocoder/ssh-key-tray/releases) 页面下载对应
系统和架构的压缩包，解压后运行：

| 平台 | 压缩包 | 可执行文件 |
| --- | --- | --- |
| Windows | `.zip` | `ssh-key-tray-vX.Y.Z-windows-<arch>.exe` |
| macOS | `.zip` | `ssh-key-tray-vX.Y.Z-macos-<arch>.app` |
| Linux | `.tar.gz` | `ssh-key-tray-vX.Y.Z-linux-<arch>` |

`<arch>` 为 `x86_64` 或 `arm64`。

### 从源码安装

需要 Python 3.10 及以上版本。

```bash
git clone https://github.com/xiaoxiaocoder/ssh-key-tray.git
cd ssh-key-tray
python -m pip install -e ".[dev]"
ssh-key-tray          # 或 python -m ssh_key_tray
```

不想安装也可直接运行：

```bash
python run.py
```

## 使用

启动后系统托盘出现图标，点击菜单可：

- **选择公钥** —— 将完整公钥复制到剪贴板。
- **生成密钥...** —— 弹窗中选择算法（Ed25519 / RSA / ECDSA）、长度、注释、密码短语和文件名，
  密钥对写入 `~/.ssh`，菜单自动刷新。需要 `PATH` 中有 `ssh-keygen`
  （Windows 10+ 的 OpenSSH 客户端自带，否则请安装 OpenSSH）。
  注意：**Ed25519 固定为 256 位**（算法本身决定长度，`ssh-keygen` 不支持对其设置 `-b`），
  这并不比 RSA-2048 弱 —— 安全性约等于 RSA-3072，且是 GitHub 推荐的算法；
  如确需自定义位数，请选择 RSA。
- **主机与私钥** —— 鼠标划开列出已配置主机，每个主机展开显示 `~/.ssh` 中带 `.pub` 的私钥，
  当前 `IdentityFile` 会有标记。选中某个私钥即把它写入该主机的 `IdentityFile`
  （会保留 `.ssh-key-tray.bak` 备份），并复制其公钥到剪贴板，方便粘贴到服务器
  `authorized_keys`。**添加主机映射...** 可把域名/IP/别名绑定到某私钥（同时保存到
  `~/.ssh_key_tray_hosts.json` 并立即写入 `~/.ssh/config`），**删除主机映射...** 可撤销；
  来自 `~/.ssh/config` 的主机需自行编辑该文件删除。

  仅写 `IdentityFile` 只是提示，ssh 仍可能尝试 ssh-agent 中的其他密钥；因此程序还会写入
  `IdentitiesOnly yes`，强制 ssh（以及 `git push`）只使用选中的私钥。git 远端必须使用对应
  主机名，例如 `github.com` 对应 `git@github.com:owner/repo.git`。可用下面命令验证：

  ```bash
  ssh -G github.com | grep -E '^(identityfile|identitiesonly) '
  ```
- **刷新列表** —— 重新扫描 `~/.ssh` 并重建菜单。
- **打开 .ssh 目录** —— 在文件管理器中打开 `~/.ssh`。
- **设置** —— 鼠标划开可见：
  - **开机自启** —— 勾选框（默认勾选），将程序注册为登录后自动启动。Windows 写入用户
    `Run` 注册表项，macOS 写入 LaunchAgent plist，Linux 写入 freedesktop 的 autostart
    `.desktop` 文件。
  - **语言** —— 在英文（默认）与中文之间切换，菜单即时更新并记住选择。
- **退出** —— 停止程序。

偏好设置保存在 `~/.ssh_key_tray.json`。复制和操作设置后会弹出系统通知确认。

可选的命令行参数：

```bash
ssh-key-tray --version
ssh-key-tray --ssh-dir /path/to/keys   # 扫描自定义目录
```

## 平台说明

- **Windows / macOS** —— 无需额外依赖。macOS 版本为仅菜单栏的 `.app`，不显示 Dock 图标。
- **Linux** —— 运行时需要基于 AppIndicator 的托盘实现。Debian/Ubuntu 可执行：

  ```bash
  sudo apt-get install libayatana-appindicator3-1 gir1.2-ayatanaappindicator3-0.1
  ```

  其他发行版需安装对应的 `libappindicator` / GTK typelib 包。若从源码安装且运行完整的
  桌面会话，`pystray` 也可自动选择可用的后端。Flet 弹窗还需要内嵌客户端所需的 GTK/GL
  运行库。
- **首次打开弹窗**：内嵌的 Flet 客户端会解压一次到 `~/.flet/client/`（约 100 MB），
  全程无需联网。

## 开发

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

打包当前平台的可分发文件：

```bash
python scripts/build.py
# 产物位于 dist/，命名为 ssh-key-tray-v<version>-<os>-<arch>.<ext>
```

构建时会将 Flet 桌面客户端（Windows 约 43 MB 压缩包）嵌入产物，确保安装后弹窗无需联网。
客户端只在构建阶段下载一次到 `.build/flet_client/`，CI 会按平台分别下载；首次运行时
程序会解压到 `~/.flet/client/`，因此压缩包体积会比普通 PyInstaller 单文件更大。

升级版本号（更新 `src/ssh_key_tray/__init__.py`，并根据 git 提交自动生成
`CHANGELOG.md` 对应版本的内容）：

```bash
python scripts/bump_version.py patch     # 或 minor / major / 1.2.3
git add -A && git commit -m "chore: bump version"
git tag v1.0.1 && git push --follow-tags
```

建议使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范编写提交信息，
这样生成的 changelog 与发版说明才能正确归类：

| 前缀 | 对应分类 |
| --- | --- |
| `feat:` | 新增 |
| `fix:` | 修复 |
| `perf:`、`refactor:` | 优化 |
| `docs:` | 文档 |
| `chore:`、`ci:`、`test:` 等 | 其他（不出现在发版说明中） |

推送 `v*` 标签会触发 GitHub Actions 矩阵构建：在 Windows/macOS/Linux 上运行测试，
根据 git 历史自动生成分类好的发版说明，并将构建产物作为附件发布到 GitHub Release。

## 项目结构

```
.
├── src/ssh_key_tray/      # 应用包（core、icons、app、cli、settings、
│                          #   i18n、keygen、hosts、dialogs、platform_utils）
├── tests/                 # pytest 测试（兼容无界面环境）
├── scripts/               # build.py、bump_version.py、changelog.py
├── .github/workflows/     # CI 与矩阵构建/发布
├── run.py                 # 源码 checkout 的便捷启动脚本
└── pyproject.toml         # 元数据、依赖、版本、入口点
```

## 许可证

[MIT](LICENSE)

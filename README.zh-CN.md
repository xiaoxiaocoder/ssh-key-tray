# SSH Key Tray

[![Build](https://github.com/yourname/ssh-key-tray/actions/workflows/build.yml/badge.svg)](https://github.com/yourname/ssh-key-tray/actions/workflows/build.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

一个常驻系统托盘的小工具，让你一键访问 SSH 公钥。启动时扫描 `~/.ssh` 下的
`*.pub` 文件，在托盘菜单中按「文件名 + 注释」列出，点击即可将完整公钥复制到剪贴板。

> **维护者提示：** 发布前请把徽章及 `[project.urls]` 中的 `yourname`
> 替换为你的 GitHub 用户名。

## 功能

- 启动及手动刷新时扫描 `~/.ssh/*.pub`。
- 菜单项同时显示文件名和注释，例如 `id_ed25519.pub  (me@laptop)`。
- 点击任意公钥即可复制完整内容到剪贴板。
- 剪贴板优先使用 `pyperclip`，失败时回退到 `tkinter`。
- 跨平台：Windows、macOS、Linux。
- 托盘图标由 Pillow 在内存中生成，无需附带图片资源。
- 可打包为单文件可执行程序 / `.app`，最终用户无需安装 Python。

## 安装

### 从 Release 安装（推荐）

到 [Releases](https://github.com/yourname/ssh-key-tray/releases) 页面下载对应
系统和架构的压缩包，解压后运行：

| 平台 | 压缩包 | 可执行文件 |
| --- | --- | --- |
| Windows | `.zip` | `ssh-key-tray-vX.Y.Z-windows-<arch>.exe` |
| macOS | `.zip` | `ssh-key-tray-vX.Y.Z-macos-<arch>.app` |
| Linux | `.tar.gz` | `ssh-key-tray-vX.Y.Z-linux-<arch>` |

`<arch>` 为 `x86_64` 或 `arm64`。

### 从源码安装

需要 Python 3.9 及以上版本。

```bash
git clone https://github.com/yourname/ssh-key-tray.git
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
- **刷新列表** —— 重新扫描 `~/.ssh` 并重建菜单。
- **打开 .ssh 目录** —— 在文件管理器中打开 `~/.ssh`。
- **退出** —— 停止程序。

每次复制后会弹出系统通知确认。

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
  桌面会话，`pystray` 也可自动选择可用的后端。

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

升级版本号（同时更新 `src/ssh_key_tray/__init__.py` 与 `CHANGELOG.md`）：

```bash
python scripts/bump_version.py patch     # 或 minor / major / 1.2.3
git add -A && git commit -m "chore: bump version"
git tag v1.0.1 && git push --follow-tags
```

推送 `v*` 标签会触发 GitHub Actions 矩阵构建：在 Windows/macOS/Linux 上运行测试，
并将构建产物作为附件发布到 GitHub Release。

## 项目结构

```
.
├── src/ssh_key_tray/      # 应用包（core、icons、app、cli）
├── tests/                 # pytest 测试（兼容无界面环境）
├── scripts/               # build.py、bump_version.py
├── .github/workflows/     # CI 与矩阵构建/发布
├── run.py                 # 源码 checkout 的便捷启动脚本
└── pyproject.toml         # 元数据、依赖、版本、入口点
```

## 许可证

[MIT](LICENSE)

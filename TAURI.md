# SSH Key Tray — Tauri + Vue 3

1.x 的 Python（pystray + Flet）实现已经重写为 **Tauri 2 + Rust 后端 + Vue 3 前端**：
托盘常驻、一键复制公钥、生成密钥、按主机绑定私钥这些能力全部保留，界面从系统菜单
换成了真正的窗口，体积和启动速度也明显更好。

1.x 的 Python 代码已在 2.0.0 中整体删除（`src/`、`tests/`、`scripts/`、`pyproject.toml`、
`requirements*.txt`、`run.py` 以及 PyInstaller 流水线），需要时从 git 历史取回。

## 目录结构

```
.
├── index.html               # Vite 入口
├── ui/                      # Vue 3 前端（TypeScript）
│   ├── main.ts
│   ├── App.vue              # 侧边栏 + 视图切换 + toast
│   ├── api.ts               # invoke 封装与类型定义
│   ├── i18n.ts              # 中英文案
│   ├── style.css            # 设计变量与全部样式（含深色模式）
│   ├── components/          # Modal / GenerateKeyDialog / AddHostDialog
│   └── views/               # KeysView / HostsView / SettingsView
├── src-tauri/               # Rust 后端
│   ├── tauri.conf.json      # 窗口、打包、图标
│   ├── capabilities/        # 权限声明
│   └── src/
│       ├── main.rs          # 装配插件、窗口与托盘生命周期
│       ├── commands.rs      # 暴露给前端的 #[tauri::command]
│       ├── tray.rs          # 动态托盘菜单（公钥列表）
│       ├── keys.rs          # 扫描 ~/.ssh/*.pub、注释、指纹
│       ├── keygen.rs        # 调 ssh-keygen 生成密钥对
│       ├── hosts.rs         # ~/.ssh/config 解析、改写、备份
│       ├── settings.rs      # 语言 / 开机自启 / ssh_dir
│       ├── paths.rs         # 主目录、ssh 目录、打开文件夹
│       ├── i18n.rs          # 托盘与后端错误的双语文案
│       └── util.rs          # 静默执行外部命令
└── .github/workflows/       # ci.yml（前端构建 + fmt/clippy）、tauri.yml（三平台打包）
```

## 开发与构建

```bash
npm install

npm run tauri:dev      # 开发模式：Vite 热更新 + cargo 增量编译
npm run build          # 只构建前端（输出 dist-ui/）
npm run tauri:build    # 编译 release 可执行文件，不生成安装包
npm run tauri:bundle   # 生成安装包：Windows msi/nsis、macOS dmg、Linux deb/AppImage
npm run tauri:dist     # 发版用：与 CI 一致（thin LTO + codegen-units=1）+ 打安装包
```

本机实测（368 个 crate，改一个 Rust 文件后重新构建）：

| 场景 | 命令 | 耗时 |
| --- | --- | --- |
| dev 增量（改一个文件） | `npm run tauri:dev` 内的 cargo | ~5.6s |
| dev 无改动 | 同上 | ~4.7s |
| release，thin LTO + cgu=1 | `npm run tauri:dist` | ~101s |
| release，无 LTO + cgu=16 | `npm run tauri:build` / `tauri:bundle` | ~4.2s |

因此 `[profile.release]` 默认取快的那一档，`tauri:dist` 用 `CARGO_PROFILE_RELEASE_LTO`
/ `CARGO_PROFILE_RELEASE_CODEGEN_UNITS` 环境变量把它调回发的档位；CI 完全一样。
代价只是 exe 从 3.9 MB 变成 4.1 MB。

注意这一档位只影响最终链接这一步：实测从 `tauri:bundle` 切到 `tauri:dist` 只重编
本 crate，25 秒内就能出包，不需要清缓存。

只想验一个安装包时只打需要的那一种；本机实测纯打包 nsis 约 11 秒、msi（WiX）约 11 秒，
两者都打则翻倍：

```bash
npm run tauri:bundle -- --bundles nsis
```

产物位置：`src-tauri/target/release/ssh-key-tray.exe`（macOS/Linux 同名二进制），
安装包在 `src-tauri/target/release/bundle/`。

### 开发模式使用独立构建目录

`npm run tauri:dev` 会通过 `scripts/tauri-dev.mjs` 把 `CARGO_TARGET_DIR` 指到
`src-tauri/target/dev-cli`，而不是默认的 `src-tauri/target`。

原因：rust-analyzer 会把 `serde_derive`、`thiserror_impl` 这类过程宏 DLL 映射进
`rust-analyzer-proc-macro-srv` 进程并一直持有。Windows 下这些文件随即不可写，
同目录的 `cargo build` 会报：

```
LINK : fatal error LNK1104: 无法打开文件 "...\target\debug\build\...\*_derive-*.dll"
```

编辑器开着时手工构建也一样，用同样的方式绕开即可：

```powershell
$env:CARGO_TARGET_DIR="$PWD\src-tauri\target\dev-cli"
cargo build --manifest-path src-tauri\Cargo.toml
```

`tauri:build` / `tauri:bundle` 不受影响，仍然输出到 `src-tauri/target/release`：
release 的过程宏 DLL 与 debug 的那批不是同一个文件，CI 也依赖默认路径。

`src-tauri/target/` 是 cargo 的编译缓存，会涨到 GB 级别（其中 `release/build/`
是依赖 `windows` crate 生成的导入库，单个文件近百 MB），但它不打进任何交付物，
可直接删除；需要回收空间时：

```bash
npm run clean          # 删除 dist-ui/ 与 src-tauri/target/
```

真正分发的 exe 只有约 3.6 MB（release profile 已开 `lto = "thin"`、`strip`、
`panic = "abort"`、`incremental = false`）。

图标从 `src-tauri/app-icon.png` 生成，替换后重新执行：

```bash
cd src-tauri && npx tauri icon app-icon.png
```

推 `v*` tag（或把版本号提交到 `main`）会触发 `.github/workflows/tauri.yml`，在
Windows / macOS(arm64+x64) / Linux 上构建；四个平台全部完成后由一个 `release` job
汇总安装包，发布到 Releases 列表。普通 PR 走 `ci.yml`（前端构建 + `cargo fmt --check` + clippy）。

依赖：Node 18+、Rust 1.77+、Windows 需要 WebView2 运行时（Win11 自带）与 MSVC 工具链，
生成密钥需要 `ssh-keygen`（Windows 10+ 自带 OpenSSH 客户端）。

## 功能对照

| 原 Python 模块 | 现在的位置 | 说明 |
| --- | --- | --- |
| `core.py` | `keys.rs` + `commands.rs` | 扫描 `*.pub`、读注释；新增 `ssh-keygen -lf` 指纹与「删除密钥对」 |
| `app.py` | `main.rs` + `tray.rs` + `commands.rs` | 菜单逻辑拆成托盘菜单与窗口命令两套入口 |
| `icons.py` | `src-tauri/icons/` | 图标改为打包资源，托盘复用窗口图标 |
| `keygen.py` | `keygen.rs` | 同样的类型 / 位数校验，`CREATE_NO_WINDOW` 避免黑框 |
| `hosts.py` | `hosts.rs` | 逐行移植：`IdentityFile` + `IdentitiesOnly yes`、备份、通配块不修改；新增「删除密钥时清理引用」 |
| `settings.py` | `settings.rs` | 自启交给 `tauri-plugin-autostart`（注册表 / LaunchAgent / autostart） |
| `i18n.py` | `i18n.rs` + `ui/i18n.ts` | 托盘与错误在 Rust，界面文案在 Vue |
| `platform_utils.py` | `paths.rs` | `explorer` / `open` / `xdg-open` |
| `dialogs.py` | `ui/components/*.vue` | 窗口内模态框替代 Flet 独立窗口 |

前端通过 `invoke` 调用 16 个命令，全部列在 `src-tauri/src/main.rs` 的 `generate_handler!` 里。

### 删除密钥

密钥列表每行的「删除」会打开确认框，必须完整输入该公钥文件名（如 `id_ed25519.pub`），
按钮才启用；后端 `delete_key` 会再校验一次，然后：

1. 删除 `~/.ssh/<name>.pub` 与同名的私钥（私钥不存在时只删公钥，并提示）；
2. 扫 `~/.ssh/config`，删掉所有指向该私钥的 `IdentityFile` 与配对的 `IdentitiesOnly yes`，
   `Host` 块因此变空时整块移除（写入前仍生成 `config.ssh-key-tray.bak`）；
3. 同步清理 `~/.ssh_key_tray_hosts.json` 中指向该密钥的映射；
4. 重建托盘菜单并通知窗口与主机页刷新。

路径校验：只允许删除 `~/.ssh` 目录下、以 `.pub` 结尾的真实文件，其他路径直接拒绝。

## 配置文件（与 1.x 共用）

| 文件 | 用途 |
| --- | --- |
| `~/.ssh_key_tray.json` | `language`（`en` / `zh`）、`autostart`、可选的 `ssh_dir` 覆盖 |
| `~/.ssh_key_tray_hosts.json` | 应用内添加的 `host -> 私钥` 映射 |
| `~/.ssh/config` | 选择私钥后写入 `IdentityFile` / `IdentitiesOnly yes`，修改前备份为 `config.ssh-key-tray.bak` |

## 交互说明

- 双击 exe 或登录自启时都**不弹窗**，只在托盘出现图标；关闭窗口同样只是隐藏回托盘。
  托盘左键单击（或再次运行程序）打开面板，退出用菜单里的「退出」。
- 托盘菜单按当前公钥动态生成，点一下直接复制，指针悬停提示会短暂显示 `Copied: xxx`。
- 托盘菜单里的「开机自启」与设置面板的开关是同一套逻辑（读写同一个配置项、同一步注册表操作），
  任一侧切换后另一侧立即同步。
- 单实例：重复启动不会再起第二个进程/托盘图标，只把已运行实例的窗口显示出来。
- 窗口里的密钥名、注释、指纹、路径都能用鼠标划选，选中后按 Ctrl+C 直接复制；
  按钮、侧边导航等控件设为不可选，拖动时不会误选中按钮文字。
- 复制成功、写入 config 成功等反馈走窗口右下角的 toast；窗口隐藏时只在托盘提示。

## 与 1.x 的差异

- 系统通知（pystray `notify`）换成应用内 toast + 托盘 tooltip：少一个通知权限，也不会被 Windows 通知中心拦掉。
- 原来 `--ssh-dir` 命令行参数改为设置文件里的 `ssh_dir` 字段，界面里只读展示并可直接打开目录。
- 密钥列表多了一列 SHA256 指纹（`ssh-keygen -lf` 读取，取不到就留空），方便确认自己复制的是哪把 key。
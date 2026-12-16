import { ref } from "vue";

export type Lang = "en" | "zh";

/** Interface language, mirrors the `language` field of ~/.ssh_key_tray.json. */
export const currentLang = ref<Lang>("zh");

type Dict = Record<string, string>;

const en: Dict = {
  "app.title": "SSH Key Manager",
  "app.tagline": "SSH keys in your tray",

  "nav.keys": "Keys",
  "nav.hosts": "Hosts",
  "nav.settings": "Settings",

  "common.refresh": "Refresh",
  "common.cancel": "Cancel",
  "common.copy": "Copy",
  "common.show": "View",
  "common.hide": "Hide",
  "common.close": "Close",

  "keys.subtitle": "{count} public keys",
  "keys.search": "Search name, comment or fingerprint",
  "keys.allTypes": "All types",
  "keys.noMatch": "No matching keys",
  "keys.generate": "Generate key",
  "keys.empty.title": "No public keys yet",
  "keys.empty.hint": "Put a .pub file into {dir}, or generate a new key pair.",
  "keys.noComment": "no comment",
  "keys.copied": "Copied {name}",
  "keys.delete": "Delete",

  "deleteKey.title": "Delete key",
  "deleteKey.warning":
    "This permanently removes the public key and its private key. Hosts in ~/.ssh/config that use this key lose their IdentityFile entry. This cannot be undone.",
  "deleteKey.privateFile": "{name} (private key, deleted as well)",
  "deleteKey.promptBefore": "Type",
  "deleteKey.promptAfter": "to confirm",
  "deleteKey.hint": "The delete button unlocks only when the name matches exactly.",
  "deleteKey.submit": "Delete key",
  "deleteKey.busy": "Deleting…",
  "deleteKey.mismatch": "The typed name does not match {name}.",
  "deleteKey.success": "Deleted {name}",
  "deleteKey.successNoPrivate": "Deleted {name} (no private key file found)",
  "deleteKey.successHosts": "Deleted {name} and cleaned {count} host entries in ~/.ssh/config",

  "toast.copied": "Copied {name}",
  "toast.copyFailed": "Copy failed: {error}",
  "toast.refreshed": "List refreshed",

  "keygen.title": "Generate SSH key",
  "keygen.type": "Key type",
  "keygen.bits": "Key length (bits)",
  "keygen.comment": "Comment",
  "keygen.commentPlaceholder": "e.g. me@laptop",
  "keygen.passphrase": "Passphrase",
  "keygen.passphrasePlaceholder": "Empty means no passphrase",
  "keygen.passphraseConfirm": "Confirm passphrase",
  "keygen.filename": "Filename",
  "keygen.submit": "Generate",
  "keygen.generating": "Generating…",
  "keygen.errMismatch": "Passphrases do not match.",
  "keygen.errFilename": "Use letters, digits, dots, dashes or underscores.",
  "keygen.hint.ed25519":
    "Ed25519 is always 256-bit (~RSA-3072 strength). GitHub recommends it.",
  "keygen.hint.rsa": "RSA length is selectable; 4096-bit is the common choice.",
  "keygen.hint.ecdsa": "ECDSA length follows the curve; 256-bit is widely accepted.",
  "keygen.success": "Generated {name}",

  "hosts.subtitle": "{count} hosts · bindings are written to ~/.ssh/config",
  "hosts.add": "Add host mapping",
  "hosts.empty.title": "No hosts configured",
  "hosts.empty.hint":
    "Declare Host + IdentityFile in ~/.ssh/config, or add a mapping here.",
  "hosts.source.config": "from config",
  "hosts.source.mapping": "added here",
  "hosts.current": "current",
  "hosts.choose": "Choose a private key…",
  "hosts.remove": "Remove",
  "hosts.confirmRemove": "Confirm?",
  "hosts.removeConfirm":
    "Remove the mapping for {host}? The matching IdentityFile is removed from ~/.ssh/config as well.",
  "hosts.applied": "IdentityFile set for {host}",
  "hosts.appliedAndCopied": "IdentityFile set for {host}, copied {name}",
  "hosts.noPub": "IdentityFile set for {host} (no .pub file found)",
  "hosts.hint":
    "Selecting a key writes IdentityFile and IdentitiesOnly yes, keeping a config.ssh-key-tray.bak backup.",
  "hosts.removed": "Removed {host}",

  "addHost.title": "Add host mapping",
  "addHost.host": "Host (domain / IP / alias)",
  "addHost.hostPlaceholder": "github.com",
  "addHost.key": "Private key",
  "addHost.submit": "Add",
  "addHost.errHost": "Enter a valid host: letters, digits, dot, underscore or dash.",
  "addHost.errHostEmpty": "Enter a host address",
  "addHost.errHostChars": "The host cannot contain spaces or line breaks",
  "addHost.errHostNoPort": "Host name or IP only — no user@, port or path",
  "addHost.errHostWildcard": "Wildcards (* ? !) are not supported — name a single host",
  "addHost.errHostTooLong": "The host is too long (253 characters at most)",
  "addHost.errKey": "Select a private key.",
  "addHost.success": "Added host {host}",
  "addHost.warning": "Host {host} added, but the SSH config update failed: {error}",
  "addHost.noKeys": "No private key with a matching .pub file was found.",

  "settings.language": "Language",
  "settings.languageHint": "The window and the tray menu switch immediately.",
  "settings.autostart": "Start on boot",
  "settings.autostartHint":
    "Runs silently in the tray after login; the window stays hidden.",
  "settings.autostartFailed": "Could not change the start-on-boot setting: {error}",
  "settings.sshDir": "SSH directory",
  "settings.sshDirHint":
    "Where *.pub files are scanned. Override it with the ssh_dir field in {file}.",
  "settings.openDir": "Open folder",
  "settings.about": "About",
  "settings.version": "Version",
  "settings.repository": "Open the source repository on GitHub",
  "settings.quote": "Let the tool handle the repetition — keep your heart for creating.",
};

const zh: Dict = {
  "app.title": "SSH 公钥管理器",
  "app.tagline": "托盘里的 SSH 公钥助手",

  "nav.keys": "密钥",
  "nav.hosts": "主机",
  "nav.settings": "设置",

  "common.refresh": "刷新",
  "common.cancel": "取消",
  "common.copy": "复制",
  "common.show": "查看",
  "common.hide": "收起",
  "common.close": "关闭",

  "keys.subtitle": "共 {count} 个公钥",
  "keys.search": "搜索文件名、注释或指纹",
  "keys.allTypes": "全部类型",
  "keys.noMatch": "没有匹配的公钥",
  "keys.generate": "生成密钥",
  "keys.empty.title": "还没有公钥",
  "keys.empty.hint": "把 .pub 文件放进 {dir}，或直接生成一对新密钥。",
  "keys.noComment": "无注释",
  "keys.copied": "已复制 {name}",
  "keys.delete": "删除",

  "deleteKey.title": "删除密钥",
  "deleteKey.warning":
    "这会永久删除公钥及其对应的私钥，~/.ssh/config 中引用该私钥的 IdentityFile 条目也会一并移除，操作不可撤销。",
  "deleteKey.privateFile": "{name}（私钥，将一并删除）",
  "deleteKey.promptBefore": "请输入",
  "deleteKey.promptAfter": "以确认",
  "deleteKey.hint": "只有完整输入文件名后，删除按钮才会启用。",
  "deleteKey.submit": "确认删除",
  "deleteKey.busy": "正在删除…",
  "deleteKey.mismatch": "输入的密钥名称与 {name} 不一致。",
  "deleteKey.success": "已删除 {name}",
  "deleteKey.successNoPrivate": "已删除 {name}（未找到对应私钥）",
  "deleteKey.successHosts": "已删除 {name}，并清理了 ~/.ssh/config 中 {count} 处引用",

  "toast.copied": "已复制 {name}",
  "toast.copyFailed": "复制失败：{error}",
  "toast.refreshed": "列表已刷新",

  "keygen.title": "生成 SSH 密钥",
  "keygen.type": "密钥类型",
  "keygen.bits": "密钥长度（位）",
  "keygen.comment": "注释",
  "keygen.commentPlaceholder": "例如 me@laptop",
  "keygen.passphrase": "密码短语",
  "keygen.passphrasePlaceholder": "留空表示不加密",
  "keygen.passphraseConfirm": "确认密码短语",
  "keygen.filename": "文件名",
  "keygen.submit": "生成",
  "keygen.generating": "正在生成…",
  "keygen.errMismatch": "两次输入的密码短语不一致。",
  "keygen.errFilename": "文件名只能包含字母、数字、点、短横线和下划线。",
  "keygen.hint.ed25519":
    "Ed25519 固定 256 位，安全性约等于 RSA 3072 位，GitHub 推荐，长度不可修改。",
  "keygen.hint.rsa": "RSA 长度可选，常用 4096 位（GitHub 支持）。",
  "keygen.hint.ecdsa": "ECDSA 长度由曲线决定，256 位即可被 GitHub 接受。",
  "keygen.success": "已生成 {name}",

  "hosts.subtitle": "共 {count} 个主机 · 绑定写入 ~/.ssh/config",
  "hosts.add": "添加主机映射",
  "hosts.empty.title": "还没有配置主机",
  "hosts.empty.hint": "在 ~/.ssh/config 中声明 Host 与 IdentityFile，或在这里添加一条映射。",
  "hosts.source.config": "来自 config",
  "hosts.source.mapping": "本应用添加",
  "hosts.current": "当前",
  "hosts.choose": "选择私钥…",
  "hosts.remove": "删除映射",
  "hosts.confirmRemove": "确认删除？",
  "hosts.removeConfirm":
    "确定删除主机 {host} 的映射吗？~/.ssh/config 中对应的 IdentityFile 也会被移除。",
  "hosts.applied": "已为 {host} 设置 IdentityFile",
  "hosts.appliedAndCopied": "已为 {host} 设置 IdentityFile，并复制 {name}",
  "hosts.noPub": "已为 {host} 设置 IdentityFile（未找到 .pub 公钥）",
  "hosts.hint":
    "选择私钥后会写入 IdentityFile 与 IdentitiesOnly yes，并保留 config.ssh-key-tray.bak 备份。",
  "hosts.removed": "已删除主机 {host}",

  "addHost.title": "添加主机映射",
  "addHost.host": "主机（域名 / IP / 别名）",
  "addHost.hostPlaceholder": "github.com",
  "addHost.key": "私钥",
  "addHost.submit": "添加",
  "addHost.errHost": "请输入有效的主机名（字母、数字、点、下划线或短横线）。",
  "addHost.errHostEmpty": "请输入主机地址",
  "addHost.errHostChars": "主机地址不能包含空格或换行",
  "addHost.errHostNoPort": "只填主机名或 IP，不要带 user@、端口或路径",
  "addHost.errHostWildcard": "不支持通配符（* ? !），请填写具体主机",
  "addHost.errHostTooLong": "主机地址过长（最多 253 个字符）",
  "addHost.errKey": "请选择一个私钥。",
  "addHost.success": "已添加主机 {host}",
  "addHost.warning": "已添加主机 {host}，但更新 SSH config 失败：{error}",
  "addHost.noKeys": "未找到带 .pub 公钥的私钥。",

  "settings.language": "语言",
  "settings.languageHint": "窗口与托盘菜单会立即切换。",
  "settings.autostart": "开机自启",
  "settings.autostartHint": "登录后在托盘静默运行，不弹出窗口。",
  "settings.autostartFailed": "无法修改开机自启设置：{error}",
  "settings.sshDir": "SSH 目录",
  "settings.sshDirHint": "扫描 *.pub 的位置，可在 {file} 中用 ssh_dir 字段覆盖。",
  "settings.openDir": "打开目录",
  "settings.about": "关于",
  "settings.version": "版本",
  "settings.repository": "在浏览器中打开 GitHub 源码仓库",
  "settings.quote": "把重复交给工具，把心力留给创造。",
};

export function t(key: string, vars?: Record<string, string | number>): string {
  const dict = currentLang.value === "zh" ? zh : en;
  let text = dict[key] ?? en[key] ?? key;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.split(`{${name}}`).join(String(value));
    }
  }
  return text;
}

export function setLang(lang: Lang): void {
  currentLang.value = lang;
}
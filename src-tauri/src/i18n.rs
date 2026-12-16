//! Minimal bilingual strings for the parts rendered outside the web view
//! (tray menu) and for errors that the Rust side raises.  The window has its
//! own copy of the dictionary in `ui/i18n.ts`.

use crate::settings::language;

pub fn t(key: &str) -> String {
    let zh = language() == "zh";
    let text = match key {
        // Tray menu
        "tray_open" => {
            if zh {
                "打开面板"
            } else {
                "Open panel"
            }
        }
        "tray_refresh" => {
            if zh {
                "刷新列表"
            } else {
                "Refresh list"
            }
        }
        "tray_open_dir" => {
            if zh {
                "打开 .ssh 目录"
            } else {
                "Open .ssh folder"
            }
        }
        "tray_quit" => {
            if zh {
                "退出"
            } else {
                "Quit"
            }
        }
        "tray_keys" => {
            if zh {
                "公钥（点击复制）"
            } else {
                "Public keys (click to copy)"
            }
        }
        "tray_autostart" => {
            if zh {
                "开机自启"
            } else {
                "Start on boot"
            }
        }
        "tray_no_keys" => {
            if zh {
                "（未找到 .pub 公钥）"
            } else {
                "(No .pub keys found)"
            }
        }
        // Errors
        "err_invalid_host" => {
            if zh {
                "主机无效（请输入域名、IP 或别名）"
            } else {
                "Invalid host (use a domain, IP or host alias)"
            }
        }
        "err_host_empty" => {
            if zh {
                "请输入主机地址"
            } else {
                "Enter a host address"
            }
        }
        "err_host_chars" => {
            if zh {
                "主机地址不能包含空格或换行"
            } else {
                "The host cannot contain spaces or line breaks"
            }
        }
        "err_host_no_port" => {
            if zh {
                "只填主机名或 IP，不要带 user@、端口或路径"
            } else {
                "Host name or IP only — no user@, port or path"
            }
        }
        "err_host_wildcard" => {
            if zh {
                "不支持通配符（* ? !），请填写具体主机"
            } else {
                "Wildcards (* ? !) are not supported — name a single host"
            }
        }
        "err_host_too_long" => {
            if zh {
                "主机地址过长（最多 253 个字符）"
            } else {
                "The host is too long (253 characters at most)"
            }
        }
        "err_key_required" => {
            if zh {
                "请选择一个私钥"
            } else {
                "A private key must be selected"
            }
        }
        "err_mapping_save" => {
            if zh {
                "无法保存主机映射"
            } else {
                "Cannot save host mapping"
            }
        }
        "err_mapping_missing" => {
            if zh {
                "未找到该主机映射"
            } else {
                "Host mapping not found"
            }
        }
        "err_config_update" => {
            if zh {
                "无法更新 SSH config"
            } else {
                "Cannot update SSH config"
            }
        }
        "err_read_key" => {
            if zh {
                "读取公钥失败"
            } else {
                "Cannot read the public key"
            }
        }
        "err_empty_file" => {
            if zh {
                "文件内容为空"
            } else {
                "The key file is empty"
            }
        }
        "err_copy" => {
            if zh {
                "复制到剪贴板失败"
            } else {
                "Could not copy to the clipboard"
            }
        }
        "err_no_keygen" => {
            if zh {
                "未找到 ssh-keygen（请安装 OpenSSH 客户端）"
            } else {
                "ssh-keygen not found on this system"
            }
        }
        "err_keygen_failed" => {
            if zh {
                "ssh-keygen 执行失败"
            } else {
                "ssh-keygen failed"
            }
        }
        "err_invalid_type" => {
            if zh {
                "不支持该密钥类型"
            } else {
                "Unsupported key type"
            }
        }
        "err_invalid_bits" => {
            if zh {
                "密钥长度无效"
            } else {
                "Invalid key length"
            }
        }
        "err_invalid_filename" => {
            if zh {
                "文件名无效（只能使用字母、数字、点、短横线或下划线）"
            } else {
                "Invalid filename: use letters, digits, dot, dash or underscore"
            }
        }
        "err_key_exists" => {
            if zh {
                "同名密钥已存在"
            } else {
                "Key already exists"
            }
        }
        "err_prepare_dir" => {
            if zh {
                "无法准备 SSH 目录"
            } else {
                "Cannot prepare the SSH directory"
            }
        }
        "err_keypair_incomplete" => {
            if zh {
                "ssh-keygen 未生成完整的密钥对"
            } else {
                "ssh-keygen did not create both key files"
            }
        }
        "err_open_dir" => {
            if zh {
                "无法打开目录"
            } else {
                "Cannot open the folder"
            }
        }
        "err_key_missing" => {
            if zh {
                "找不到该公钥文件（可能已被移动或删除）"
            } else {
                "The public key file no longer exists"
            }
        }
        "err_key_outside" => {
            if zh {
                "只能删除 .ssh 目录下的公钥"
            } else {
                "Only public keys inside the .ssh folder can be deleted"
            }
        }
        "err_confirm_mismatch" => {
            if zh {
                "输入的密钥名称不匹配，删除已取消"
            } else {
                "The typed key name does not match, deletion cancelled"
            }
        }
        "err_delete_key" => {
            if zh {
                "删除密钥失败"
            } else {
                "Cannot delete the key"
            }
        }
        "err_open_url" => {
            if zh {
                "无法打开链接"
            } else {
                "Cannot open the link"
            }
        }
        "err_bad_url" => {
            if zh {
                "只允许打开 https:// 链接"
            } else {
                "Only https:// links are allowed"
            }
        }
        other => other,
    };
    text.to_string()
}

/// `t(key)` followed by a technical detail, e.g. `Cannot update SSH config: …`.
pub fn t_with(key: &str, detail: &str) -> String {
    format!("{}: {}", t(key), detail)
}

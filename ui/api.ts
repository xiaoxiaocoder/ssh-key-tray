import { invoke } from "@tauri-apps/api/core";

export interface KeyInfo {
  name: string;
  path: string;
  comment: string;
  keyType: string;
  fingerprint: string;
}

export interface KeyTypeOption {
  keyType: string;
  bits: number[];
  defaultBits: number;
  defaultFilename: string;
}

export interface KeyOptions {
  keyType: string;
  bits: number;
  comment: string;
  passphrase: string;
  filename: string;
}

export interface HostInfo {
  host: string;
  keyPath: string;
  keyName: string;
  source: "config" | "mapping";
}

export interface PrivateKeyOption {
  name: string;
  path: string;
}

export interface DeleteKeyResult {
  name: string;
  removedPrivate: boolean;
  hostsTouched: number;
}

export interface SettingsView {
  language: "en" | "zh";
  autostart: boolean;
  sshDir: string;
  settingsPath: string;
  version: string;
}

/** Thin typed wrapper around the Rust commands (see src-tauri/src/commands.rs). */
export const api = {
  listKeys: () => invoke<KeyInfo[]>("list_keys"),
  readKey: (path: string) => invoke<string>("read_key", { path }),
  copyPublicKey: (path: string) => invoke<string>("copy_public_key", { path }),
  deleteKey: (path: string, confirm: string) =>
    invoke<DeleteKeyResult>("delete_key", { path, confirm }),
  keyTypeOptions: () => invoke<KeyTypeOption[]>("key_type_options"),
  generateKey: (options: KeyOptions) => invoke<KeyInfo>("generate_key", { options }),

  listHosts: () => invoke<HostInfo[]>("list_hosts"),
  privateKeys: () => invoke<PrivateKeyOption[]>("private_keys"),
  setHostKey: (host: string, keyPath: string) => invoke<string>("set_host_key", { host, keyPath }),
  addHostMapping: (host: string, keyPath: string) => invoke<string>("add_host_mapping", { host, keyPath }),
  removeHostMapping: (host: string) => invoke<void>("remove_host_mapping", { host }),

  getSettings: () => invoke<SettingsView>("get_settings"),
  setLanguage: (language: string) => invoke<void>("set_language", { language }),
  setAutostart: (enabled: boolean) => invoke<boolean>("set_autostart", { enabled }),

  openSshDir: () => invoke<void>("open_ssh_dir"),
  openUrl: (url: string) => invoke<void>("open_url", { url }),
  refreshAll: () => invoke<KeyInfo[]>("refresh_all"),
};
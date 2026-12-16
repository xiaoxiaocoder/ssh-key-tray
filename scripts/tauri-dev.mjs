// Starts `tauri dev` in a build directory that rust-analyzer never touches.
//
// Why: rust-analyzer loads proc-macro DLLs (serde_derive, thiserror_impl,
// zerofrom_derive, ...) into rust-analyzer-proc-macro-srv and keeps them mapped
// for as long as the editor is open. Windows then refuses to overwrite those
// files, so any debug `cargo build` fails with
//   LINK : fatal error LNK1104: 无法打开文件 "...\target\debug\build\...\*_derive-*.dll"
// Building dev runs into their own target dir sidesteps the conflict entirely;
// `tauri:build` / `tauri:bundle` keep using the standard path (release DLLs are
// separate files, and CI expects src-tauri/target).
import { spawn } from "node:child_process";
import path from "node:path";

const isWindows = process.platform === "win32";
const tauriBin = path.join(
  process.cwd(),
  "node_modules",
  ".bin",
  isWindows ? "tauri.cmd" : "tauri",
);

const env = {
  ...process.env,
  // Absolute path: tauri runs cargo with cwd = src-tauri, so a relative value
  // would resolve to src-tauri/src-tauri/target/...
  CARGO_TARGET_DIR:
    process.env.CARGO_TARGET_DIR || path.resolve("src-tauri", "target", "dev-cli"),
};

const child = spawn(`"${tauriBin}"`, ["dev", ...process.argv.slice(2)], {
  stdio: "inherit",
  env,
  shell: isWindows,
});

child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
  } else {
    process.exit(code ?? 1);
  }
});
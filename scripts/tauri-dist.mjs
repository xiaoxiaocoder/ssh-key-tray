// Builds the artifacts that get shipped: same flags CI uses, so a local run and
// a tagged workflow run produce comparable binaries.
//
// [profile.release] in Cargo.toml is tuned for local speed (lto = false,
// codegen-units = 16, i.e. ~4s after touching one file). The extra optimization
// below is what the release assets should carry, and it costs ~100s per build,
// so it is opt-in here and set explicitly in .github/workflows/tauri.yml.
//
// Note: switching between the two settings invalidates every crate, so the first
// `tauri:dist` after normal `tauri:bundle` runs is a full rebuild (~2 min).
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
  CARGO_PROFILE_RELEASE_LTO: "thin",
  CARGO_PROFILE_RELEASE_CODEGEN_UNITS: "1",
};

const child = spawn(`"${tauriBin}"`, ["build", ...process.argv.slice(2)], {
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
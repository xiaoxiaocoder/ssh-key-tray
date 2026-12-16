import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// The Rust side (src-tauri) talks to this dev server; keep the port fixed.
export default defineConfig({
  plugins: [vue()],
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
    watch: {
      // Rust sources are rebuilt by cargo, not by Vite.
      ignored: ["**/src-tauri/**"],
    },
  },
  build: {
    // Tauri ships a WebView2 / WKWebView / WebKitGTK runtime, all recent.
    target: "chrome110",
    outDir: "dist-ui",
    emptyOutDir: true,
  },
});
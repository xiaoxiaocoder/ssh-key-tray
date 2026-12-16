<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from "vue";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import KeysView from "./views/KeysView.vue";
import HostsView from "./views/HostsView.vue";
import SettingsView from "./views/SettingsView.vue";
import { api } from "./api";
import { setLang, t } from "./i18n";
import { pushToast, toasts } from "./toast";

type Tab = "keys" | "hosts" | "settings";

const tab = ref<Tab>("keys");
const version = ref("");
const keyCount = ref(0);
const hostCount = ref(0);
const reloadToken = ref(0);
const contentRef = ref<HTMLElement | null>(null);
let unlisteners: UnlistenFn[] = [];

const tabs: { id: Tab; labelKey: string }[] = [
  { id: "keys", labelKey: "nav.keys" },
  { id: "hosts", labelKey: "nav.hosts" },
];

const icons: Record<Tab, string> = {
  keys: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="4"/><path d="M10.9 10.9 20 20"/><path d="M16.5 16.5 18 15"/><path d="M19.5 19.5 21 18"/></svg>',
  hosts:
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="7" rx="2"/><rect x="3" y="13" width="18" height="7" rx="2"/><path d="M7 7.5h.01M7 16.5h.01"/></svg>',
  settings:
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.1 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/></svg>',
};

async function loadCounts() {
  try {
    const [keys, hosts] = await Promise.all([api.listKeys(), api.listHosts()]);
    keyCount.value = keys.length;
    hostCount.value = hosts.length;
  } catch {
    /* the backend is only unavailable when running outside Tauri */
  }
}

function onChanged() {
  reloadToken.value += 1;
  void loadCounts();
}

onMounted(async () => {
  try {
    const settings = await api.getSettings();
    setLang(settings.language === "en" ? "en" : "zh");
    version.value = settings.version;
  } catch {
    /* ignore */
  }
  await loadCounts();

  unlisteners = await Promise.all([
    listen<string>("key-copied", (event) =>
      pushToast(t("toast.copied", { name: event.payload }), "success"),
    ),
    listen<string>("copy-failed", (event) =>
      pushToast(t("toast.copyFailed", { error: event.payload }), "error"),
    ),
    listen("keys-changed", onChanged),
    listen("hosts-changed", onChanged),
    listen("settings-changed", onChanged),
  ]);
});

onUnmounted(() => {
  unlisteners.forEach((stop) => stop());
});

// Each pane keeps its own scroll offset; start a freshly opened pane at the top.
watch(tab, () => {
  if (contentRef.value) contentRef.value.scrollTop = 0;
});
</script>

<template>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="8" cy="8" r="4" />
            <path d="M10.9 10.9 20 20" />
            <path d="M16.5 16.5 18 15" />
          </svg>
        </div>
        <div>
          <div class="brand-title">{{ t("app.title") }}</div>
          <div class="brand-sub">{{ t("app.tagline") }}</div>
        </div>
      </div>

      <nav class="nav">
        <button
          v-for="item in tabs"
          :key="item.id"
          class="nav-item"
          :class="{ active: tab === item.id }"
          @click="tab = item.id"
        >
          <span v-html="icons[item.id]" />
          <span>{{ t(item.labelKey) }}</span>
          <span v-if="item.id === 'keys' && keyCount" class="nav-count">{{ keyCount }}</span>
          <span v-else-if="item.id === 'hosts' && hostCount" class="nav-count">{{ hostCount }}</span>
        </button>
      </nav>

      <div class="sidebar-foot">
        <button
          class="nav-item"
          :class="{ active: tab === 'settings' }"
          @click="tab = 'settings'"
        >
          <span v-html="icons.settings" />
          <span>{{ t("nav.settings") }}</span>
          <span class="app-meta" :title="`SSH Key Tray v${version}`">
            SSH Key Tray<span v-if="version"> · v{{ version }}</span>
          </span>
        </button>
      </div>
    </aside>

    <main class="main">
      <!--
        All three views stay mounted: switching tabs only toggles visibility, so
        the panes never re-fetch or flash an empty state while the data arrives.
      -->
      <div class="content" ref="contentRef">
        <div v-show="tab === 'keys'">
          <KeysView :reload-token="reloadToken" @changed="onChanged" />
        </div>
        <div v-show="tab === 'hosts'">
          <HostsView :reload-token="reloadToken" @changed="onChanged" />
        </div>
        <div v-show="tab === 'settings'" class="pane-settings">
          <SettingsView :reload-token="reloadToken" @changed="onChanged" />
        </div>
      </div>
    </main>

    <div class="toast-wrap">
      <div v-for="toast in toasts" :key="toast.id" class="toast" :class="toast.type">
        {{ toast.message }}
      </div>
    </div>
  </div>
</template>
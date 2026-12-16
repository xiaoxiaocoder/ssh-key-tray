<script setup lang="ts">
import { ref, watch } from "vue";
import { api, type SettingsView } from "../api";
import { setLang, t, type Lang } from "../i18n";
import { pushToast } from "../toast";

const props = defineProps<{ reloadToken: number }>();
const emit = defineEmits<{ (event: "changed"): void }>();

const settings = ref<SettingsView | null>(null);
const busy = ref(false);

async function load() {
  try {
    settings.value = await api.getSettings();
  } catch (exception) {
    pushToast(String(exception), "error");
  }
}

async function chooseLang(lang: Lang) {
  if (busy.value) return;
  busy.value = true;
  try {
    await api.setLanguage(lang);
    setLang(lang);
    await load();
    emit("changed");
  } catch (exception) {
    pushToast(String(exception), "error");
  } finally {
    busy.value = false;
  }
}

async function toggleAutostart() {
  if (!settings.value || busy.value) return;
  const next = !settings.value.autostart;
  busy.value = true;
  try {
    await api.setAutostart(next);
    await load();
  } catch (exception) {
    pushToast(t("settings.autostartFailed", { error: String(exception) }), "error");
    await load();
  } finally {
    busy.value = false;
  }
}

async function openDir() {
  try {
    await api.openSshDir();
  } catch (exception) {
    pushToast(String(exception), "error");
  }
}

watch(() => props.reloadToken, () => void load());
void load();
</script>

<template>
  <header class="page-head">
    <div>
      <h1>{{ t("nav.settings") }}</h1>
      <div class="sub">{{ t("settings.languageHint") }}</div>
    </div>
  </header>

  <div class="card">
    <div class="section">
      <div class="setting-row">
        <div class="setting-label">
          <div class="section-title">{{ t("settings.language") }}</div>
          <div class="section-hint">{{ t("settings.languageHint") }}</div>
        </div>
        <div class="segmented" style="width: 240px">
          <button
            :class="{ active: settings?.language === 'en' }"
            :disabled="busy"
            @click="chooseLang('en')"
          >
            English
          </button>
          <button
            :class="{ active: settings?.language === 'zh' }"
            :disabled="busy"
            @click="chooseLang('zh')"
          >
            中文
          </button>
        </div>
      </div>

      <div class="setting-row">
        <div class="setting-label">
          <div class="section-title">{{ t("settings.autostart") }}</div>
          <div class="section-hint">{{ t("settings.autostartHint") }}</div>
        </div>
        <button
          class="switch"
          :class="{ on: settings?.autostart }"
          :disabled="busy"
          :aria-pressed="settings?.autostart ?? false"
          @click="toggleAutostart"
        />
      </div>

      <div class="setting-row">
        <div class="setting-label">
          <div class="section-title">{{ t("settings.sshDir") }}</div>
          <div class="section-hint">
            {{ t("settings.sshDirHint", { file: settings?.settingsPath ?? "~/.ssh_key_tray.json" }) }}
          </div>
          <div class="mono" style="margin-top: 6px">{{ settings?.sshDir }}</div>
        </div>
        <button class="btn btn-ghost btn-sm" @click="openDir">{{ t("settings.openDir") }}</button>
      </div>
    </div>

    <div class="section">
      <div class="section-title">{{ t("settings.about") }}</div>
      <div class="section-hint">
        SSH Key Tray · {{ t("settings.version") }} {{ settings?.version ?? "—" }}
      </div>
      <div class="mono" style="margin-top: 6px">{{ settings?.settingsPath }}</div>
    </div>
  </div>
</template>
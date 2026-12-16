<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { api, type KeyInfo } from "../api";
import { t } from "../i18n";
import { pushToast } from "../toast";
import GenerateKeyDialog from "../components/GenerateKeyDialog.vue";
import DeleteKeyDialog from "../components/DeleteKeyDialog.vue";

const props = defineProps<{ reloadToken: number }>();
const emit = defineEmits<{ (event: "changed"): void }>();

const keys = ref<KeyInfo[]>([]);
const sshDir = ref("");
const loading = ref(false);
const search = ref("");
const typeFilter = ref("");
const expanded = ref<string | null>(null);
const bodies = ref<Record<string, string>>({});
const dialogOpen = ref(false);
const deleteTarget = ref<KeyInfo | null>(null);

const filtered = computed(() => {
  const query = search.value.trim().toLowerCase();
  return keys.value.filter((key) => {
    if (typeFilter.value && badge(key) !== typeFilter.value) return false;
    if (!query) return true;
    // keyType is the raw `ssh-ed25519` / `sk-ssh-ed25519@openssh.com` string, the
    // badge is the short label shown on the card, so both spellings match.
    return [key.name, key.comment, key.fingerprint, key.keyType, badge(key)]
      .join(" ")
      .toLowerCase()
      .includes(query);
  });
});

// One entry per protocol actually present, so the dropdown never lists types the
// user does not have.
const typeOptions = computed(() => {
  const seen = new Set<string>();
  for (const key of keys.value) seen.add(badge(key));
  return [...seen].sort();
});

watch(typeOptions, (options) => {
  if (typeFilter.value && !options.includes(typeFilter.value)) typeFilter.value = "";
});

function badge(key: KeyInfo): string {
  const type = key.keyType.toLowerCase();
  if (type.includes("ed25519")) return "ED25519";
  if (type.includes("sk-ecdsa")) return "ECDSA-SK";
  if (type.includes("ecdsa")) return "ECDSA";
  if (type.includes("sk-ssh") || type.includes("sk-")) return "RSA-SK";
  if (type.includes("rsa")) return "RSA";
  if (type.includes("dss")) return "DSA";
  return key.keyType.replace(/^ssh-/, "").toUpperCase() || "KEY";
}

/** Tag colour family, so each protocol is recognisable at a glance. */
function tagTone(key: KeyInfo): string {
  const label = badge(key);
  if (label.startsWith("ED25519")) return "ed25519";
  if (label.startsWith("RSA")) return "rsa";
  if (label.startsWith("ECDSA")) return "ecdsa";
  if (label.startsWith("DSA")) return "dsa";
  return "other";
}

async function load() {
  loading.value = true;
  try {
    const [list, settings] = await Promise.all([api.listKeys(), api.getSettings()]);
    keys.value = list;
    sshDir.value = settings.sshDir;
  } catch (exception) {
    pushToast(String(exception), "error");
  } finally {
    loading.value = false;
  }
}

async function copy(key: KeyInfo) {
  try {
    await api.copyPublicKey(key.path);
    pushToast(t("toast.copied", { name: key.name }), "success");
  } catch (exception) {
    pushToast(String(exception), "error");
  }
}

async function toggle(key: KeyInfo) {
  if (expanded.value === key.path) {
    expanded.value = null;
    return;
  }
  expanded.value = key.path;
  if (bodies.value[key.path] === undefined) {
    try {
      bodies.value[key.path] = await api.readKey(key.path);
    } catch (exception) {
      pushToast(String(exception), "error");
    }
  }
}

async function refresh() {
  try {
    await api.refreshAll();
    await load();
    emit("changed");
    pushToast(t("toast.refreshed"), "success");
  } catch (exception) {
    pushToast(String(exception), "error");
  }
}

function onCreated() {
  dialogOpen.value = false;
  void load();
  emit("changed");
}

function onDeleted() {
  deleteTarget.value = null;
  if (expanded.value) expanded.value = null;
  void load();
  emit("changed");
}

watch(() => props.reloadToken, () => void load());
void load();
</script>

<template>
  <header class="page-head">
    <div>
      <h1>{{ t("nav.keys") }}</h1>
      <div class="sub">{{ t("keys.subtitle", { count: keys.length }) }}</div>
    </div>
    <div class="toolbar">
      <select v-model="typeFilter" class="type-select" :aria-label="t('keys.allTypes')">
        <option value="">{{ t("keys.allTypes") }}</option>
        <option v-for="type in typeOptions" :key="type" :value="type">{{ type }}</option>
      </select>
      <div class="search">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </svg>
        <input v-model="search" :placeholder="t('keys.search')" spellcheck="false" />
      </div>
      <button class="btn" :disabled="loading" @click="refresh">{{ t("common.refresh") }}</button>
      <button class="btn btn-primary" @click="dialogOpen = true">{{ t("keys.generate") }}</button>
    </div>
  </header>

  <div v-if="keys.length === 0 && !loading" class="card empty">
    <div class="empty-title">{{ t("keys.empty.title") }}</div>
    <div>{{ t("keys.empty.hint", { dir: sshDir || "~/.ssh" }) }}</div>
  </div>

  <template v-else>
    <div v-if="filtered.length === 0" class="card empty">{{ t("keys.noMatch") }}</div>

    <div class="list">
      <div v-for="key in filtered" :key="key.path" class="card key-card">
        <span class="key-tag" :class="`key-tag--${tagTone(key)}`">{{ badge(key) }}</span>

        <div class="row">
          <div class="row-main">
            <div class="row-title">{{ key.name }}</div>
            <div class="row-sub">{{ key.comment || t("keys.noComment") }}</div>
            <div v-if="key.fingerprint" class="fingerprint">{{ key.fingerprint }}</div>
            <pre v-if="expanded === key.path" class="key-body">{{ bodies[key.path] ?? "…" }}</pre>
          </div>

          <div class="row-actions">
            <button class="btn btn-sm btn-ghost" @click="toggle(key)">
              {{ expanded === key.path ? t("common.hide") : t("common.show") }}
            </button>
            <button class="btn btn-sm btn-primary" @click="copy(key)">
              {{ t("common.copy") }}
            </button>
            <button class="btn btn-sm btn-danger" @click="deleteTarget = key">
              {{ t("keys.delete") }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </template>

  <GenerateKeyDialog :open="dialogOpen" @close="dialogOpen = false" @created="onCreated" />
  <DeleteKeyDialog :target="deleteTarget" @close="deleteTarget = null" @deleted="onDeleted" />
</template>
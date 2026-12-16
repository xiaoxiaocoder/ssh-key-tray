<script setup lang="ts">
import { ref, watch } from "vue";
import { api, type HostInfo, type PrivateKeyOption } from "../api";
import { t } from "../i18n";
import { pushToast } from "../toast";
import AddHostDialog from "../components/AddHostDialog.vue";

const props = defineProps<{ reloadToken: number }>();
const emit = defineEmits<{ (event: "changed"): void }>();

const hosts = ref<HostInfo[]>([]);
const privateKeys = ref<PrivateKeyOption[]>([]);
const busyHost = ref<string | null>(null);
const confirming = ref<string | null>(null);
const dialogOpen = ref(false);

async function load() {
  try {
    const [hostList, keyList] = await Promise.all([api.listHosts(), api.privateKeys()]);
    hosts.value = hostList;
    privateKeys.value = keyList;
  } catch (exception) {
    pushToast(String(exception), "error");
  }
}

function onChange(host: HostInfo, event: Event) {
  const value = (event.target as HTMLSelectElement).value;
  if (!value) return;
  void applyKey(host, value);
}

async function applyKey(host: HostInfo, keyPath: string) {
  busyHost.value = host.host;
  try {
    const copied = await api.setHostKey(host.host, keyPath);
    pushToast(
      copied
        ? t("hosts.appliedAndCopied", { host: host.host, name: copied })
        : t("hosts.noPub", { host: host.host }),
      copied ? "success" : "info",
    );
    emit("changed");
  } catch (exception) {
    pushToast(String(exception), "error");
  } finally {
    busyHost.value = null;
    await load();
  }
}

async function remove(host: HostInfo) {
  if (confirming.value !== host.host) {
    confirming.value = host.host;
    window.setTimeout(() => {
      if (confirming.value === host.host) confirming.value = null;
    }, 3500);
    return;
  }
  confirming.value = null;
  try {
    await api.removeHostMapping(host.host);
    pushToast(t("hosts.removed", { host: host.host }), "success");
    emit("changed");
  } catch (exception) {
    pushToast(String(exception), "error");
  } finally {
    await load();
  }
}

function onCreated() {
  dialogOpen.value = false;
  void load();
  emit("changed");
}

watch(() => props.reloadToken, () => void load());
void load();
</script>

<template>
  <header class="page-head">
    <div>
      <h1>{{ t("nav.hosts") }}</h1>
      <div class="sub">{{ t("hosts.subtitle", { count: hosts.length }) }}</div>
    </div>
    <div class="toolbar">
      <button class="btn btn-primary" :disabled="privateKeys.length === 0" @click="dialogOpen = true">
        {{ t("hosts.add") }}
      </button>
    </div>
  </header>

  <div v-if="hosts.length === 0" class="card empty">
    <div class="empty-title">{{ t("hosts.empty.title") }}</div>
    <div>{{ t("hosts.empty.hint") }}</div>
  </div>

  <template v-else>
    <div class="list">
      <div v-for="host in hosts" :key="host.host" class="card">
        <div class="row">
          <div class="row-main">
            <div class="row-title">
              {{ host.host }}
              <span class="badge" :class="{ 'badge-muted': host.source === 'config' }">
                {{ host.source === "config" ? t("hosts.source.config") : t("hosts.source.mapping") }}
              </span>
            </div>
            <div class="row-sub" :title="host.keyPath">{{ host.keyPath }}</div>
          </div>

          <div class="row-actions">
            <select
              class="select"
              :value="host.keyPath"
              :disabled="busyHost === host.host"
              @change="onChange(host, $event)"
            >
              <option value="">{{ t("hosts.choose") }}</option>
              <option v-for="key in privateKeys" :key="key.path" :value="key.path">
                {{ key.name }}
              </option>
            </select>

            <button
              v-if="host.source === 'mapping'"
              class="btn btn-sm btn-danger"
              @click="remove(host)"
            >
              {{ confirming === host.host ? t("hosts.confirmRemove") : t("hosts.remove") }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <p class="section-hint" style="margin-top: 14px">{{ t("hosts.hint") }}</p>
  </template>

  <AddHostDialog
    :open="dialogOpen"
    :keys="privateKeys"
    @close="dialogOpen = false"
    @created="onCreated"
  />
</template>
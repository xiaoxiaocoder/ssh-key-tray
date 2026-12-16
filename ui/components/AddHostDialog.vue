<script setup lang="ts">
import { ref, watch } from "vue";
import { api, type PrivateKeyOption } from "../api";
import { t } from "../i18n";
import { pushToast } from "../toast";
import Modal from "./Modal.vue";

const props = defineProps<{ open: boolean; keys: PrivateKeyOption[] }>();
const emit = defineEmits<{
  (event: "close"): void;
  (event: "created"): void;
}>();

const host = ref("");
const keyPath = ref("");
const error = ref("");
const busy = ref(false);

watch(
  () => props.open,
  (open) => {
    if (!open) return;
    host.value = "";
    keyPath.value = props.keys[0]?.path ?? "";
    error.value = "";
    busy.value = false;
  },
  { immediate: true },
);

async function submit() {
  error.value = "";
  const name = host.value.trim();
  if (!/^[A-Za-z0-9._:-]+$/.test(name)) {
    error.value = t("addHost.errHost");
    return;
  }
  if (!keyPath.value) {
    error.value = t("addHost.errKey");
    return;
  }

  busy.value = true;
  try {
    const warning = await api.addHostMapping(name, keyPath.value);
    if (warning) {
      pushToast(t("addHost.warning", { host: name, error: warning }), "error");
    } else {
      pushToast(t("addHost.success", { host: name }), "success");
    }
    emit("created");
  } catch (exception) {
    error.value = String(exception);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <Modal v-if="open" :title="t('addHost.title')" @close="emit('close')">
    <div class="modal-body">
      <div class="field">
        <label class="field-label" for="host-name">{{ t("addHost.host") }}</label>
        <input
          id="host-name"
          v-model="host"
          :placeholder="t('addHost.hostPlaceholder')"
          spellcheck="false"
          autocomplete="off"
        />
      </div>

      <div class="field">
        <label class="field-label" for="host-key">{{ t("addHost.key") }}</label>
        <select id="host-key" v-model="keyPath">
          <option v-for="option in keys" :key="option.path" :value="option.path">
            {{ option.name }}
          </option>
        </select>
        <div v-if="keys.length === 0" class="field-hint">{{ t("addHost.noKeys") }}</div>
      </div>

      <p v-if="error" class="form-error">{{ error }}</p>
    </div>

    <div class="modal-foot">
      <button class="btn btn-ghost" @click="emit('close')">{{ t("common.cancel") }}</button>
      <button class="btn btn-primary" :disabled="busy || keys.length === 0" @click="submit">
        {{ t("addHost.submit") }}
      </button>
    </div>
  </Modal>
</template>
<script setup lang="ts">
import { computed, ref, watch } from "vue";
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

const MAX_HOST_LEN = 253;
const MAX_LABEL_LEN = 63;
// Same set the Rust side refuses: anything that would change the meaning of the
// Host line (`user@host`, ports, paths, quotes) or inject new directives.
const FORBIDDEN = /[@/\\#"';`$&|=,<>()[\]{}]/;

function isIpv4(value: string): boolean {
  const parts = value.split(".");
  return (
    parts.length === 4 &&
    parts.every(
      (part) =>
        /^\d{1,3}$/.test(part) &&
        (part === "0" || !part.startsWith("0")) &&
        Number(part) <= 255,
    )
  );
}

function isIpv6(value: string): boolean {
  const address = value.split("%")[0];
  if (!address.includes(":") || !/^[0-9A-Fa-f:.]+$/.test(address)) return false;
  const halves = address.split("::");
  if (halves.length > 2) return false;
  const groups = (half: string) => (half ? half.split(":").filter(Boolean) : []);
  const left = groups(halves[0]);
  const right = halves.length === 2 ? groups(halves[1]) : [];
  const valid = [...left, ...right].every(
    (group) => /^[0-9A-Fa-f]{1,4}$/.test(group) || isIpv4(group),
  );
  if (!valid) return false;
  const total = left.length + right.length;
  return halves.length === 2 ? total <= 7 : total === 8;
}

function isDnsName(value: string): boolean {
  return value.split(".").every(
    (label) =>
      label.length >= 1 &&
      label.length <= MAX_LABEL_LEN &&
      !label.startsWith("-") &&
      !label.endsWith("-") &&
      /^[A-Za-z0-9_-]+$/.test(label),
  );
}

/** Mirrors `hosts::validate_host` on the Rust side; returns a message or null. */
function validateHost(raw: string): string | null {
  const value = raw.trim();
  if (!value) return t("addHost.errHostEmpty");
  if (/[\s\u0000-\u001f]/.test(value)) return t("addHost.errHostChars");
  if (/[*?!]/.test(value)) return t("addHost.errHostWildcard");
  if (FORBIDDEN.test(value)) return t("addHost.errHostNoPort");
  if (value.length > MAX_HOST_LEN + 1) return t("addHost.errHostTooLong");

  const body = value.endsWith(".") ? value.slice(0, -1) : value;
  if (!body || body.length > MAX_HOST_LEN) return t("addHost.errHostTooLong");
  if (body.includes(":")) return isIpv6(body) ? null : t("addHost.errHostNoPort");
  if (body.split(".").every((part) => /^\d+$/.test(part))) {
    return isIpv4(body) ? null : t("addHost.errHost");
  }
  return isDnsName(body) ? null : t("addHost.errHost");
}

const hostError = computed(() => (host.value.trim() ? validateHost(host.value) : null));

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
  const problem = validateHost(host.value);
  if (problem) {
    error.value = problem;
    return;
  }
  const name = host.value.trim();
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
          maxlength="255"
          :aria-invalid="!!hostError"
        />
        <div v-if="hostError" class="field-hint field-hint-error">{{ hostError }}</div>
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
      <button class="btn btn-primary" :disabled="busy || keys.length === 0 || !!hostError" @click="submit">
        {{ t("addHost.submit") }}
      </button>
    </div>
  </Modal>
</template>
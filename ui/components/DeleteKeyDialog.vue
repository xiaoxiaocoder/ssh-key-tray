<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { api, type KeyInfo } from "../api";
import { t } from "../i18n";
import { pushToast } from "../toast";
import Modal from "./Modal.vue";

const props = defineProps<{ target: KeyInfo | null }>();
const emit = defineEmits<{
  (event: "close"): void;
  (event: "deleted", result: { name: string }): void;
}>();

const typed = ref("");
const busy = ref(false);
const error = ref("");

const name = computed(() => props.target?.name ?? "");
const privateName = computed(() => name.value.replace(/\.pub$/i, ""));
const matched = computed(() => typed.value.trim().toLowerCase() === name.value.toLowerCase());

watch(
  () => props.target,
  () => {
    typed.value = "";
    busy.value = false;
    error.value = "";
  },
);

async function submit() {
  if (!props.target || busy.value) return;
  if (!matched.value) {
    error.value = t("deleteKey.mismatch", { name: name.value });
    return;
  }

  busy.value = true;
  error.value = "";
  try {
    const result = await api.deleteKey(props.target.path, typed.value.trim());
    const message = result.hostsTouched
      ? t("deleteKey.successHosts", { name: result.name, count: result.hostsTouched })
      : result.removedPrivate
        ? t("deleteKey.success", { name: result.name })
        : t("deleteKey.successNoPrivate", { name: result.name });
    pushToast(message, "success");
    emit("deleted", { name: result.name });
  } catch (exception) {
    error.value = String(exception);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <Modal v-if="target" :title="t('deleteKey.title')">
    <div class="modal-body">
      <p class="delete-warning">{{ t("deleteKey.warning") }}</p>

      <ul class="delete-files">
        <li>{{ target.path }}</li>
        <li>{{ t("deleteKey.privateFile", { name: privateName }) }}</li>
      </ul>

      <div class="field">
        <label class="field-label">
          {{ t("deleteKey.promptBefore") }}<code class="confirm-name">{{ name }}</code>{{ t("deleteKey.promptAfter") }}
        </label>
        <input
          id="delete-confirm"
          v-model="typed"
          spellcheck="false"
          autocomplete="off"
          :placeholder="name"
          @keydown.enter="submit"
        />
        <div class="field-hint">{{ t("deleteKey.hint") }}</div>
      </div>

      <p v-if="error" class="form-error">{{ error }}</p>
    </div>

    <div class="modal-foot">
      <button class="btn btn-ghost" @click="emit('close')">{{ t("common.cancel") }}</button>
      <button class="btn btn-danger-solid" :disabled="!matched || busy" @click="submit">
        {{ busy ? t("deleteKey.busy") : t("deleteKey.submit") }}
      </button>
    </div>
  </Modal>
</template>
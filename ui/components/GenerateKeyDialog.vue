<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { api, type KeyInfo, type KeyTypeOption } from "../api";
import { t } from "../i18n";
import { pushToast } from "../toast";
import Modal from "./Modal.vue";

const props = defineProps<{ open: boolean }>();
const emit = defineEmits<{
  (event: "close"): void;
  (event: "created", key: KeyInfo): void;
}>();

const options = ref<KeyTypeOption[]>([]);
const keyType = ref("ed25519");
const bits = ref(256);
const comment = ref("");
const passphrase = ref("");
const confirmation = ref("");
const filename = ref("");
const filenameTouched = ref(false);
const error = ref("");
const busy = ref(false);

const selected = computed(() => options.value.find((item) => item.keyType === keyType.value));
const hint = computed(() => t(`keygen.hint.${keyType.value}`));

async function reset() {
  error.value = "";
  busy.value = false;
  comment.value = "";
  passphrase.value = "";
  confirmation.value = "";
  filenameTouched.value = false;
  try {
    options.value = await api.keyTypeOptions();
  } catch (exception) {
    error.value = String(exception);
    return;
  }
  selectType(options.value[0]?.keyType ?? "ed25519");
}

function selectType(type: string) {
  keyType.value = type;
  const item = options.value.find((option) => option.keyType === type);
  bits.value = item?.defaultBits ?? 256;
  if (!filenameTouched.value) {
    filename.value = item?.defaultFilename ?? `id_${type}`;
  }
}

function onFilenameInput(event: Event) {
  filenameTouched.value = true;
  filename.value = (event.target as HTMLInputElement).value;
}

async function submit() {
  error.value = "";
  if (passphrase.value !== confirmation.value) {
    error.value = t("keygen.errMismatch");
    return;
  }
  if (!filename.value.trim()) {
    error.value = t("keygen.errFilename");
    return;
  }

  busy.value = true;
  try {
    const key = await api.generateKey({
      keyType: keyType.value,
      bits: bits.value,
      comment: comment.value.trim(),
      passphrase: passphrase.value,
      filename: filename.value.trim(),
    });
    pushToast(t("keygen.success", { name: key.name }), "success");
    emit("created", key);
  } catch (exception) {
    error.value = String(exception);
  } finally {
    busy.value = false;
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) void reset();
  },
  { immediate: true },
);
</script>

<template>
  <Modal v-if="open" :title="t('keygen.title')" @close="emit('close')">
    <div class="modal-body">
      <div class="field">
        <span class="field-label">{{ t("keygen.type") }}</span>
        <div class="segmented">
          <button
            v-for="option in options"
            :key="option.keyType"
            :class="{ active: keyType === option.keyType }"
            @click="selectType(option.keyType)"
          >
            {{ option.keyType.toUpperCase() }}
          </button>
        </div>
      </div>

      <div class="grid-2">
        <div class="field">
          <label class="field-label" for="keygen-bits">{{ t("keygen.bits") }}</label>
          <select
            id="keygen-bits"
            :value="bits"
            :disabled="keyType === 'ed25519'"
            @change="bits = Number(($event.target as HTMLSelectElement).value)"
          >
            <option v-for="value in selected?.bits ?? [bits]" :key="value" :value="value">
              {{ value }}
            </option>
          </select>
        </div>
        <div class="field">
          <label class="field-label" for="keygen-filename">{{ t("keygen.filename") }}</label>
          <input
            id="keygen-filename"
            :value="filename"
            spellcheck="false"
            @input="onFilenameInput"
          />
        </div>
      </div>

      <div class="field">
        <div class="field-hint" style="margin-top: 0">{{ hint }}</div>
      </div>

      <div class="field">
        <label class="field-label" for="keygen-comment">{{ t("keygen.comment") }}</label>
        <input
          id="keygen-comment"
          v-model="comment"
          :placeholder="t('keygen.commentPlaceholder')"
          spellcheck="false"
        />
      </div>

      <div class="grid-2">
        <div class="field">
          <label class="field-label" for="keygen-pass">{{ t("keygen.passphrase") }}</label>
          <input
            id="keygen-pass"
            v-model="passphrase"
            type="password"
            :placeholder="t('keygen.passphrasePlaceholder')"
          />
        </div>
        <div class="field">
          <label class="field-label" for="keygen-pass2">{{ t("keygen.passphraseConfirm") }}</label>
          <input id="keygen-pass2" v-model="confirmation" type="password" />
        </div>
      </div>

      <p v-if="error" class="form-error">{{ error }}</p>
    </div>

    <div class="modal-foot">
      <button class="btn btn-ghost" @click="emit('close')">{{ t("common.cancel") }}</button>
      <button class="btn btn-primary" :disabled="busy" @click="submit">
        {{ busy ? t("keygen.generating") : t("keygen.submit") }}
      </button>
    </div>
  </Modal>
</template>
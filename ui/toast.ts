import { ref } from "vue";

export interface ToastItem {
  id: number;
  message: string;
  type: "success" | "error" | "info";
}

export const toasts = ref<ToastItem[]>([]);

let sequence = 0;

export function pushToast(message: string, type: ToastItem["type"] = "info"): void {
  const id = ++sequence;
  toasts.value = [...toasts.value, { id, message, type }];
  const lifetime = type === "error" ? 5200 : 2600;
  window.setTimeout(() => {
    toasts.value = toasts.value.filter((item) => item.id !== id);
  }, lifetime);
}
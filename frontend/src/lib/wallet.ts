import { ref, watch } from "vue";
import type { PaymentMethod } from "@/lib/api/client";

/**
 * The user's payment methods, kept in this browser (there are no accounts yet).
 * One shared ref for the whole app; persisted to localStorage on every change.
 */
const KEY = "don-mango.wallet";

function load(): PaymentMethod[] {
  try {
    const stored = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(stored) ? stored : [];
  } catch {
    return [];
  }
}

const wallet = ref<PaymentMethod[]>(load());

watch(
  wallet,
  (methods) => {
    try {
      localStorage.setItem(KEY, JSON.stringify(methods));
    } catch {
      // Storage unavailable (private mode): the wallet lasts for this session only.
    }
  },
  { deep: true },
);

export function useWallet() {
  return wallet;
}

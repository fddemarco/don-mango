<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { api, type Catalog, type PaymentKind } from "@/lib/api/client";
import { capitalize, formatPaymentMethod } from "@/lib/format";
import { useWallet } from "@/lib/wallet";

const wallet = useWallet();
const catalog = ref<Catalog | null>(null);
const form = reactive({ issuer: "", network: "", kind: "credit" as PaymentKind });

function add() {
  const method = {
    issuer: form.issuer.trim() || null,
    network: form.network || null,
    kind: form.kind,
  };
  const exists = wallet.value.some(
    (m) => m.issuer === method.issuer && m.network === method.network && m.kind === method.kind,
  );
  if (!exists) wallet.value.push(method);
  form.issuer = "";
}

function remove(index: number) {
  wallet.value.splice(index, 1);
}

onMounted(async () => {
  catalog.value = (await api.GET("/api/promotions/catalog")).data ?? null;
});
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-3">
    <section class="card lg:col-span-2">
      <h2 class="mb-1 text-lg font-semibold">My wallet</h2>
      <p class="mb-3 text-sm text-slate-500">
        The cards and wallets you pay with. Promotions are filtered to these. They're saved in this
        browser only.
      </p>
      <p v-if="!wallet.length" class="text-sm text-slate-500">No payment methods yet. Add one →</p>
      <ul class="divide-y divide-slate-100">
        <li v-for="(m, i) in wallet" :key="i" class="flex items-center justify-between py-2">
          <span>{{ formatPaymentMethod(m) }}</span>
          <button class="btn btn-danger" @click="remove(i)">Remove</button>
        </li>
      </ul>
    </section>

    <section class="card">
      <h2 class="mb-3 text-lg font-semibold">Add a payment method</h2>
      <form class="space-y-3" @submit.prevent="add">
        <label class="block text-sm">
          Bank or wallet
          <input v-model="form.issuer" class="input" list="issuers" required />
          <datalist id="issuers">
            <option v-for="i in catalog?.issuers ?? []" :key="i" :value="i" />
          </datalist>
        </label>
        <label class="block text-sm">
          Type
          <select v-model="form.kind" class="input">
            <option v-for="k in catalog?.kinds ?? []" :key="k" :value="k">
              {{ capitalize(k) }}
            </option>
          </select>
        </label>
        <label class="block text-sm">
          Card network
          <select v-model="form.network" class="input">
            <option value="">None (e.g. a wallet balance)</option>
            <option v-for="n in catalog?.networks ?? []" :key="n" :value="n">{{ n }}</option>
          </select>
        </label>
        <button class="btn btn-primary" type="submit">Add</button>
      </form>
    </section>
  </div>
</template>

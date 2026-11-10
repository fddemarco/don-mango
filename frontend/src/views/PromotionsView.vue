<script setup lang="ts">
import { onMounted, reactive, ref, watch } from "vue";
import {
  api,
  errorMessage,
  type Catalog,
  type Category,
  type Promotion,
  type PromotionSearch,
} from "@/lib/api/client";
import {
  capitalize,
  formatBenefit,
  formatDays,
  formatMoney,
  formatPaymentMethod,
} from "@/lib/format";
import { useWallet } from "@/lib/wallet";

const wallet = useWallet();
const catalog = ref<Catalog | null>(null);
const promotions = ref<Promotion[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);

const filters = reactive({
  category: null as Category | null,
  q: "",
  day: new Date().toISOString().slice(0, 10),
  amount: 50000 as number | null,
  onlyMine: wallet.value.length > 0,
});

async function search() {
  loading.value = true;
  error.value = null;
  const body: PromotionSearch = {
    category: filters.category,
    q: filters.q.trim() || null,
    day: filters.day || null,
    amount: filters.amount || null,
    wallet: filters.onlyMine ? wallet.value : null,
  };
  const { data, error: apiError } = await api.POST("/api/promotions/search", { body });
  promotions.value = data ?? [];
  if (apiError) error.value = errorMessage(apiError);
  loading.value = false;
}

// Re-search as filters change; debounce so typing doesn't fire a request per key.
let timer: ReturnType<typeof setTimeout> | undefined;
watch(filters, () => {
  clearTimeout(timer);
  timer = setTimeout(search, 250);
});

onMounted(async () => {
  catalog.value = (await api.GET("/api/promotions/catalog")).data ?? null;
  await search();
});
</script>

<template>
  <div class="space-y-4">
    <section class="card space-y-3">
      <div class="flex flex-wrap gap-2">
        <button
          class="btn"
          :class="{ 'btn-primary': filters.category === null }"
          @click="filters.category = null"
        >
          All
        </button>
        <button
          v-for="c in catalog?.categories ?? []"
          :key="c"
          class="btn"
          :class="{ 'btn-primary': filters.category === c }"
          @click="filters.category = c"
        >
          {{ capitalize(c) }}
        </button>
      </div>
      <div class="grid gap-3 sm:grid-cols-4">
        <label class="block text-sm sm:col-span-2">
          Search
          <input v-model="filters.q" class="input" placeholder="Merchant or promotion" />
        </label>
        <label class="block text-sm">
          Day
          <input v-model="filters.day" type="date" class="input" />
        </label>
        <label class="block text-sm">
          I'm spending
          <input v-model.number="filters.amount" type="number" min="0" step="1000" class="input" />
        </label>
      </div>
      <label class="flex items-center gap-2 text-sm">
        <input v-model="filters.onlyMine" type="checkbox" />
        Only promotions for my payment methods
        <span class="text-slate-500">
          ({{ wallet.length }} in
          <RouterLink to="/wallet" class="text-indigo-600 hover:underline">my wallet</RouterLink>)
        </span>
      </label>
    </section>

    <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
    <p v-else-if="loading" class="text-sm text-slate-500">Searching…</p>
    <p v-else-if="!promotions.length" class="text-sm text-slate-500">
      No promotions match.
      <template v-if="filters.onlyMine && !wallet.length">
        Add your cards and wallets in
        <RouterLink to="/wallet" class="underline">My wallet</RouterLink>.
      </template>
    </p>

    <ul class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      <li v-for="p in promotions" :key="p.promotion_key" class="card flex flex-col gap-2">
        <div class="flex items-start justify-between gap-2">
          <div>
            <p class="text-xs tracking-wide text-slate-500 uppercase">
              {{ p.category }} · {{ p.merchant }}
            </p>
            <h3 class="font-semibold">{{ p.title }}</h3>
          </div>
          <span
            v-if="p.estimated_savings"
            class="shrink-0 rounded-full bg-emerald-100 px-2 py-0.5 text-sm font-semibold text-emerald-800"
            :title="`Estimated savings on ${formatMoney(filters.amount, p.currency)}`"
          >
            −{{ formatMoney(p.estimated_savings, p.currency) }}
          </span>
        </div>
        <p class="text-sm font-medium text-indigo-700">{{ formatBenefit(p) }}</p>
        <ul class="flex flex-wrap gap-1">
          <li
            v-for="(pm, i) in p.payment_methods"
            :key="i"
            class="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-700"
          >
            {{ formatPaymentMethod(pm) }}
          </li>
        </ul>
        <p class="mt-auto text-xs text-slate-500">
          {{ formatDays(p.days_of_week) }} · until {{ p.valid_to }}
          <template v-if="p.min_purchase">
            · min {{ formatMoney(p.min_purchase, p.currency) }}</template
          >
        </p>
      </li>
    </ul>
  </div>
</template>

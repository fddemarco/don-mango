<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import {
  api,
  errorMessage,
  type Catalog,
  type Category,
  type IssuerMonth,
  type IssuerScore,
  type PaymentKind,
} from "@/lib/api/client";
import { capitalize, formatMoney } from "@/lib/format";

const catalog = ref<Catalog | null>(null);
const ranking = ref<IssuerScore[]>([]);
const monthly = ref<IssuerMonth[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);

const filters = reactive({
  category: null as Category | null,
  kind: null as PaymentKind | null,
  days: 90,
  amount: 50000,
});

async function load() {
  loading.value = true;
  error.value = null;
  const query = {
    category: filters.category,
    kind: filters.kind,
    amount: filters.amount || 50000,
  };
  const [r, m] = await Promise.all([
    api.GET("/api/insights/issuers", { params: { query: { ...query, days: filters.days } } }),
    api.GET("/api/insights/issuers/monthly", { params: { query: { ...query, days: 180 } } }),
  ]);
  ranking.value = r.data ?? [];
  monthly.value = m.data ?? [];
  if (r.error) error.value = errorMessage(r.error);
  loading.value = false;
}

const top = computed(() => Math.max(1, ...ranking.value.map((s) => s.avg_daily_savings)));

// Month columns and an issuer -> month -> value lookup for the trend table.
const months = computed(() => [...new Set(monthly.value.map((m) => m.month))].sort());
const trend = computed(() => {
  const byIssuer = new Map<string, Map<string, number>>();
  for (const m of monthly.value) {
    if (!byIssuer.has(m.issuer)) byIssuer.set(m.issuer, new Map());
    byIssuer.get(m.issuer)!.set(m.month, m.avg_daily_savings);
  }
  return ranking.value.map((s) => ({ issuer: s.issuer, values: byIssuer.get(s.issuer) }));
});

function monthLabel(iso: string): string {
  return new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { month: "short" });
}

watch(filters, load);
onMounted(async () => {
  catalog.value = (await api.GET("/api/promotions/catalog")).data ?? null;
  await load();
});
</script>

<template>
  <div class="space-y-4">
    <section class="card grid gap-3 sm:grid-cols-4">
      <label class="block text-sm">
        Category
        <select v-model="filters.category" class="input">
          <option :value="null">All</option>
          <option v-for="c in catalog?.categories ?? []" :key="c" :value="c">
            {{ capitalize(c) }}
          </option>
        </select>
      </label>
      <label class="block text-sm">
        Payment type
        <select v-model="filters.kind" class="input">
          <option :value="null">All</option>
          <option v-for="k in catalog?.kinds ?? []" :key="k" :value="k">{{ capitalize(k) }}</option>
        </select>
      </label>
      <label class="block text-sm">
        Period
        <select v-model.number="filters.days" class="input">
          <option :value="30">Last 30 days</option>
          <option :value="90">Last 90 days</option>
          <option :value="180">Last 180 days</option>
          <option :value="365">Last year</option>
        </select>
      </label>
      <label class="block text-sm">
        Typical purchase
        <input v-model.number="filters.amount" type="number" min="1" step="1000" class="input" />
      </label>
    </section>

    <section class="card overflow-x-auto">
      <h2 class="mb-1 text-lg font-semibold">Best banks and wallets</h2>
      <p class="mb-3 text-sm text-slate-500">
        Ranked by the best saving each one offered per day on a
        {{ formatMoney(filters.amount) }} purchase, averaged over the period (days without
        promotions count as zero).
      </p>
      <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
      <p v-else-if="loading" class="text-sm text-slate-500">Loading…</p>
      <p v-else-if="!ranking.length" class="text-sm text-slate-500">
        No history yet. Load promotions from the Pipelines page.
      </p>
      <table v-else class="table">
        <thead>
          <tr>
            <th>#</th>
            <th>Issuer</th>
            <th class="w-1/3">Avg. daily saving</th>
            <th class="text-right">Best saving</th>
            <th class="text-right">Days with promos</th>
            <th class="text-right">Avg. discount</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(s, i) in ranking" :key="s.issuer">
            <td class="text-slate-500">{{ i + 1 }}</td>
            <td class="font-medium">{{ s.issuer }}</td>
            <td>
              <div class="flex items-center gap-2">
                <div
                  class="h-2 rounded bg-indigo-500"
                  :style="{ width: `${(s.avg_daily_savings / top) * 100}%` }"
                />
                <span class="shrink-0 tabular-nums">{{ formatMoney(s.avg_daily_savings) }}</span>
              </div>
            </td>
            <td class="text-right tabular-nums">{{ formatMoney(s.best_savings) }}</td>
            <td class="text-right tabular-nums">{{ s.days_with_promotions }}</td>
            <td class="text-right tabular-nums">
              {{ s.avg_discount_pct === null ? "—" : `${s.avg_discount_pct.toFixed(0)}%` }}
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="months.length" class="card overflow-x-auto">
      <h2 class="mb-3 text-lg font-semibold">Monthly trend (avg. daily saving)</h2>
      <table class="table">
        <thead>
          <tr>
            <th>Issuer</th>
            <th v-for="m in months" :key="m" class="text-right">{{ monthLabel(m) }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in trend" :key="row.issuer">
            <td class="font-medium">{{ row.issuer }}</td>
            <td v-for="m in months" :key="m" class="text-right tabular-nums">
              {{ formatMoney(row.values?.get(m) ?? 0) }}
            </td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

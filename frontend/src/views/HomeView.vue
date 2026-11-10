<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api, errorMessage, type Health } from "@/lib/api/client";

const health = ref<Health | null>(null);
const error = ref<string | null>(null);

onMounted(async () => {
  const { data, error: apiError } = await api.GET("/api/health");
  if (data) health.value = data;
  else error.value = errorMessage(apiError);
});
</script>

<template>
  <section class="card">
    <h2 class="mb-3 text-lg font-semibold">Status</h2>
    <p v-if="error" class="text-sm text-red-600">API unreachable: {{ error }}</p>
    <p v-else-if="!health" class="text-sm text-slate-500">Checking…</p>
    <dl v-else class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
      <dt class="text-slate-500">API</dt>
      <dd>{{ health.status }}</dd>
      <dt class="text-slate-500">Database</dt>
      <dd>{{ health.database }}</dd>
    </dl>
  </section>
</template>

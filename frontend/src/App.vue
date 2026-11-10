<script setup lang="ts">
import { routes } from "./router";

const nav = routes.filter((r) => r.meta && !r.meta.admin);
const adminNav = routes.filter((r) => r.meta?.admin);
</script>

<template>
  <div class="min-h-screen">
    <header class="border-b border-slate-200 bg-white">
      <div class="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
        <span class="font-semibold">🥭 Don Mango</span>
        <nav class="flex gap-4 text-sm">
          <RouterLink
            v-for="r in nav"
            :key="r.path"
            :to="r.path"
            class="text-slate-600 hover:text-slate-900"
            exact-active-class="font-semibold text-indigo-600"
          >
            {{ r.meta?.title }}
          </RouterLink>
        </nav>
        <nav class="ml-auto flex gap-3 text-xs">
          <RouterLink
            v-for="r in adminNav"
            :key="r.path"
            :to="r.path"
            class="text-slate-400 hover:text-slate-700"
            exact-active-class="font-semibold text-indigo-600"
          >
            {{ r.meta?.title }}
          </RouterLink>
        </nav>
      </div>
    </header>
    <main class="mx-auto max-w-6xl px-4 py-6">
      <RouterView />
    </main>
  </div>
</template>

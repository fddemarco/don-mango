---
name: add-page
description: Add a new page/view to the Vue frontend, wired to the typed API client and the nav. Use for any new UI screen.
---

# Add a UI page (Vue 3)

1. Make sure the backend endpoint exists and the types are current. Run `make gen-api` if the API changed (see the `add-endpoint` skill).
2. Create `frontend/src/views/<Name>View.vue`:
   ```vue
   <script setup lang="ts">
   import { onMounted, ref } from "vue";
   import { api, errorMessage, type Thing } from "@/lib/api/client";

   const items = ref<Thing[]>([]);
   const error = ref<string | null>(null);

   onMounted(async () => {
     const { data, error: apiError } = await api.GET("/api/things");
     if (data) items.value = data;
     else error.value = errorMessage(apiError);
   });
   </script>

   <template>
     <section class="card">
       <h2 class="mb-3 text-lg font-semibold">Title</h2>
       <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
       <!-- … -->
     </section>
   </template>
   ```
3. Register it in `frontend/src/router.ts`: `{ path: "/<name>", component: <Name>View, meta: { title: "<Title>" } }`. Routes with `meta.title` appear in the nav automatically.
4. Test the page as a user sees it: `frontend/src/views/<Name>View.test.ts` renders the page with the `api` client mocked (copy `HomeView.test.ts`) and asserts on visible text for the loaded and error states. Put reusable pieces in `frontend/src/components/`.
5. Style with Tailwind and the shared `.card`, `.btn`, `.btn-primary`, `.input` and `.table` classes.
6. While iterating, run only the page's test file (`cd frontend && pnpm test <path>`). Finish with `make lint test`. Then check it in the browser with `make dev` and http://localhost:5173/<name>, and stop the servers when you're done.

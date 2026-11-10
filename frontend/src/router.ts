import { createRouter, createWebHistory } from "vue-router";
import HomeView from "./views/HomeView.vue";
import DataView from "./views/DataView.vue";
import PipelinesView from "./views/PipelinesView.vue";
import RunsView from "./views/RunsView.vue";
export const routes = [
  { path: "/", component: HomeView, meta: { title: "Home" } },
  { path: "/pipelines", component: PipelinesView, meta: { title: "Pipelines" } },
  { path: "/runs", component: RunsView, meta: { title: "Runs" } },
  { path: "/data", component: DataView, meta: { title: "Data" } },
];

export const router = createRouter({ history: createWebHistory(), routes });

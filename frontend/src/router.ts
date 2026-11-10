import { createRouter, createWebHistory } from "vue-router";
import BanksView from "./views/BanksView.vue";
import DataView from "./views/DataView.vue";
import HomeView from "./views/HomeView.vue";
import PipelinesView from "./views/PipelinesView.vue";
import PromotionsView from "./views/PromotionsView.vue";
import RunsView from "./views/RunsView.vue";
import WalletView from "./views/WalletView.vue";

// `meta.title` puts a route in the nav; `meta.admin` groups it with the data tooling.
export const routes = [
  { path: "/", component: PromotionsView, meta: { title: "Promotions" } },
  { path: "/wallet", component: WalletView, meta: { title: "My wallet" } },
  { path: "/banks", component: BanksView, meta: { title: "Best banks" } },
  { path: "/pipelines", component: PipelinesView, meta: { title: "Pipelines", admin: true } },
  { path: "/runs", component: RunsView, meta: { title: "Runs", admin: true } },
  { path: "/data", component: DataView, meta: { title: "Data", admin: true } },
  { path: "/status", component: HomeView, meta: { title: "Status", admin: true } },
];

export const router = createRouter({ history: createWebHistory(), routes });

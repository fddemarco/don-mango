import { render, screen } from "@testing-library/vue";
import { beforeEach, expect, it, vi } from "vitest";
import { api } from "@/lib/api/client";
import PromotionsView from "./PromotionsView.vue";

vi.mock("@/lib/api/client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api/client")>()),
  api: { GET: vi.fn(), POST: vi.fn() },
}));

const promotion = {
  promotion_key: "sample:1",
  provider: "sample",
  title: "20% off en SuperAhorro",
  description: null,
  merchant: "SuperAhorro",
  category: "supermarket",
  benefit_type: "percent_off",
  discount_pct: 20,
  discount_amount: null,
  cap_amount: null,
  min_purchase: null,
  installments: null,
  currency: "ARS",
  payment_methods: [{ issuer: "Banco Norte", network: "visa", kind: "credit" }],
  days_of_week: [2],
  valid_from: "2026-11-01",
  valid_to: "2026-11-30",
  channel: "both",
  url: null,
  estimated_savings: 10000,
};

beforeEach(() => {
  vi.mocked(api.GET).mockResolvedValue({
    data: { categories: ["supermarket", "food"], kinds: [], issuers: [], networks: [] },
  } as never);
  vi.mocked(api.POST).mockReset();
});

it("lists promotions with their benefit, payment methods and estimated savings", async () => {
  vi.mocked(api.POST).mockResolvedValue({ data: [promotion] } as never);
  render(PromotionsView, { global: { stubs: ["RouterLink"] } });
  expect(await screen.findByText("20% off en SuperAhorro")).toBeTruthy();
  expect(screen.getByText("Banco Norte · visa · credit")).toBeTruthy();
  expect(screen.getByText(/−\$\s?10\.000/)).toBeTruthy();
  expect(screen.getByText("Supermarket")).toBeTruthy();
});

it("says when nothing matches", async () => {
  vi.mocked(api.POST).mockResolvedValue({ data: [] } as never);
  render(PromotionsView, { global: { stubs: ["RouterLink"] } });
  expect(await screen.findByText(/No promotions match/)).toBeTruthy();
});

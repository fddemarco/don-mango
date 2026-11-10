import { render, screen } from "@testing-library/vue";
import { expect, it, vi } from "vitest";
import { api } from "@/lib/api/client";
import BanksView from "./BanksView.vue";

vi.mock("@/lib/api/client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api/client")>()),
  api: { GET: vi.fn() },
}));

it("ranks issuers by historical savings", async () => {
  vi.mocked(api.GET).mockImplementation((async (path: string) => {
    if (path === "/api/insights/issuers")
      return {
        data: [
          {
            issuer: "Banco Norte",
            avg_daily_savings: 4000,
            best_savings: 10000,
            days_with_promotions: 60,
            avg_active_promotions: 2,
            avg_discount_pct: 25,
          },
          {
            issuer: "PagoYa",
            avg_daily_savings: 1500,
            best_savings: 5000,
            days_with_promotions: 30,
            avg_active_promotions: 1,
            avg_discount_pct: null,
          },
        ],
      };
    if (path === "/api/insights/issuers/monthly")
      return {
        data: [
          {
            month: "2026-10-01",
            issuer: "Banco Norte",
            avg_daily_savings: 4200,
            days_with_promotions: 20,
          },
        ],
      };
    return { data: { categories: [], kinds: [], issuers: [], networks: [] } };
  }) as never);
  render(BanksView);
  expect(await screen.findByText("Best banks and wallets")).toBeTruthy();
  const rows = await screen.findAllByRole("row");
  expect(rows[1]?.textContent).toContain("Banco Norte");
  expect(rows[2]?.textContent).toContain("PagoYa");
  expect(screen.getByText("25%")).toBeTruthy();
  expect(screen.getByText("Monthly trend (avg. daily saving)")).toBeTruthy();
});

import { render, screen } from "@testing-library/vue";
import { beforeEach, expect, it, vi } from "vitest";
import { api } from "@/lib/api/client";
import HomeView from "./HomeView.vue";

vi.mock("@/lib/api/client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api/client")>()),
  api: { GET: vi.fn() },
}));

beforeEach(() => vi.mocked(api.GET).mockReset());

it("shows API and database status", async () => {
  vi.mocked(api.GET).mockResolvedValue({ data: { status: "ok", database: "ok" } } as never);
  render(HomeView);
  expect(await screen.findByText("Database")).toBeTruthy();
  expect(screen.getAllByText("ok")).toHaveLength(2);
});

it("reports an unreachable API", async () => {
  vi.mocked(api.GET).mockResolvedValue({ error: { detail: "Database unavailable" } } as never);
  render(HomeView);
  expect(await screen.findByText("API unreachable: Database unavailable")).toBeTruthy();
});

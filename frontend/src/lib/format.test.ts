import { describe, expect, it } from "vitest";
import {
  formatBenefit,
  formatCell,
  formatDays,
  formatDuration,
  formatPaymentMethod,
} from "./format";

describe("formatDuration", () => {
  it("formats seconds, minutes and hours", () => {
    const start = "2024-01-01T00:00:00Z";
    expect(formatDuration(start, "2024-01-01T00:00:01.5Z")).toBe("1.5s");
    expect(formatDuration(start, "2024-01-01T00:02:05Z")).toBe("2m 5s");
    expect(formatDuration(start, "2024-01-01T03:10:00Z")).toBe("3h 10m");
  });

  it("handles invalid input", () => {
    expect(formatDuration("nope")).toBe("—");
  });
});

describe("formatCell", () => {
  it("renders nulls and objects", () => {
    expect(formatCell(null)).toBe("∅");
    expect(formatCell({ a: 1 })).toBe('{"a":1}');
    expect(formatCell(3.5)).toBe("3.5");
  });
});

describe("promotion formatting", () => {
  const base = { discount_pct: null, discount_amount: null, cap_amount: null, installments: null };

  it("summarizes each benefit type", () => {
    const pct = { ...base, benefit_type: "cashback", discount_pct: 20, currency: "ARS" };
    expect(formatBenefit(pct)).toBe("20% cashback");
    expect(formatBenefit({ ...pct, cap_amount: 5000 })).toMatch(
      /^20% cashback · up to \$\s?5\.000$/,
    );
    const cuotas = { ...base, benefit_type: "installments", installments: 6, currency: "ARS" };
    expect(formatBenefit(cuotas)).toBe("6 interest-free installments");
  });

  it("treats unset payment fields and days as 'any'", () => {
    expect(formatPaymentMethod({ issuer: null, network: "visa", kind: "credit" })).toBe(
      "Any bank · visa · credit",
    );
    expect(formatDays([])).toBe("Every day");
    expect(formatDays([0, 6])).toBe("Mon, Sun");
  });
});

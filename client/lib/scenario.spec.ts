import { describe, expect, it } from "vitest";
import { calculate } from "./scenario";

const base = { upfront_investment: 100, annual_revenue: 80, annual_cost: 60 };

describe("calculate", () => {
  it("uses the totals when there is no detail", () => {
    expect(calculate(base)).toEqual({ revenue: 80, cost: 60, profit: 20, margin: 25, payback: 5 });
    expect(calculate({ ...base, annual_cost: 90 }).payback).toBeNull();
    expect(calculate({ ...base, annual_revenue: 0 }).margin).toBeNull();
  });

  it("uses price, sales and cost items when they are known", () => {
    const costs = [{ name: "Rent", annual_amount: 30 }, { name: "Staff", annual_amount: 20 }];
    expect(calculate({ ...base, price_per_sale: 2, sales_per_year: 50, costs })).toMatchObject({ revenue: 100, cost: 50, profit: 50, payback: 2 });
  });
});

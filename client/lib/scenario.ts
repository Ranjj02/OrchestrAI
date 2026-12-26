import type { Scenario } from "./api";

export type Numbers = Pick<Scenario, "upfront_investment" | "annual_revenue" | "annual_cost" | "price_per_sale" | "sales_per_year" | "costs">;

/** The same arithmetic as scenario_metrics() on the server. */
export function calculate(n: Numbers) {
  const revenue = n.price_per_sale && n.sales_per_year ? n.price_per_sale * n.sales_per_year : n.annual_revenue;
  const cost = n.costs?.length ? n.costs.reduce((sum, c) => sum + c.annual_amount, 0) : n.annual_cost;
  const profit = revenue - cost;
  return {
    revenue, cost, profit,
    margin: revenue ? (profit / revenue) * 100 : null,
    payback: profit > 0 ? n.upfront_investment / profit : null,
  };
}

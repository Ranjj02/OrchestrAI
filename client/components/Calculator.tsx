import { useLayoutEffect, useRef, useState } from "react";
import { Button, Panel } from "@/components/bits";
import type { Scenario } from "@/lib/api";
import { calculate, Numbers } from "@/lib/scenario";
import { cn } from "@/lib/utils";

const compact = (n: number) => n.toLocaleString(undefined, { notation: "compact", maximumFractionDigits: 1 });

/** Change one number and see at once what it does to profit and payback. */
export function Calculator({ scenarios }: { scenarios: Scenario[] }) {
  const [index, setIndex] = useState(0);
  const scenario = scenarios[Math.min(index, scenarios.length - 1)];
  return (
    <Panel>
      <h2 className="text-lg font-bold">Try your own numbers</h2>
      <p className="mt-1 text-soft">These start as the agent's estimates. Change any of them. Your changes are not saved.</p>
      {scenarios.length > 1 && (
        <label className="mt-4 block font-semibold">
          Scenario
          <select value={index} onChange={(e) => setIndex(Number(e.target.value))}
            className="mt-1.5 block h-12 w-full rounded-xl border border-line bg-white px-3 font-normal">
            {scenarios.map((s, i) => <option key={i} value={i}>{s.name}</option>)}
          </select>
        </label>
      )}
      <Editor key={index} scenario={scenario} />
    </Panel>
  );
}

function Editor({ scenario }: { scenario: Scenario }) {
  const [now, setNow] = useState<Numbers>(scenario);
  const before = calculate(scenario);
  const after = calculate(now);
  const detailed = !!(scenario.price_per_sale && scenario.sales_per_year);

  const fields: [string, number, (value: number) => Numbers][] = [
    ["Money needed to start", now.upfront_investment, (v) => ({ ...now, upfront_investment: v })],
    ...(detailed
      ? [
        ["Price per sale", now.price_per_sale ?? 0, (v: number) => ({ ...now, price_per_sale: v, annual_revenue: 0 })],
        ["Sales per year", now.sales_per_year ?? 0, (v: number) => ({ ...now, sales_per_year: v, annual_revenue: 0 })],
      ] as [string, number, (value: number) => Numbers][]
      : [["Income per year", now.annual_revenue, (v: number) => ({ ...now, annual_revenue: v })]] as [string, number, (value: number) => Numbers][]),
    ...(now.costs?.length
      ? now.costs.map((c, i) => [
        `${c.name} per year`, c.annual_amount,
        (v: number) => ({ ...now, costs: now.costs!.map((x, j) => (j === i ? { ...x, annual_amount: v } : x)) }),
      ] as [string, number, (value: number) => Numbers])
      : [["Costs per year", now.annual_cost, (v: number) => ({ ...now, annual_cost: v })]] as [string, number, (value: number) => Numbers][]),
  ];
  const results: [string, string, string, boolean][] = [
    ["Profit per year", `${scenario.currency} ${compact(after.profit)}`, `${scenario.currency} ${compact(before.profit)}`, after.profit < 0],
    ["Margin", after.margin == null ? "None" : `${after.margin.toFixed(1)}%`, before.margin == null ? "None" : `${before.margin.toFixed(1)}%`, (after.margin ?? 0) < 0],
    ["Money back after", after.payback == null ? "Never" : `${after.payback.toFixed(1)} years`, before.payback == null ? "Never" : `${before.payback.toFixed(1)} years`, after.payback == null],
  ];
  return (
    <>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        {fields.map(([label, value, change]) => (
          <label key={label} className="block text-[15px] font-semibold">
            {label}
            <NumberInput value={value} onChange={(v) => setNow(change(v))} />
          </label>
        ))}
      </div>
      <dl aria-live="polite" className="mt-5 grid gap-4 rounded-2xl bg-leaf p-5 sm:grid-cols-3">
        {results.map(([label, value, original, bad]) => (
          <div key={label}>
            <dt className="text-sm text-soft">{label}</dt>
            <dd className={cn("text-2xl font-bold tabular-nums", bad ? "text-brick" : "text-forest")}>{value}</dd>
            {value !== original && <dd className="text-sm text-soft">Was {original}</dd>}
          </div>
        ))}
      </dl>
      {scenario.basis && <p className="mt-4 text-[15px] text-soft">Based on: {scenario.basis}</p>}
      <Button className="mt-4" onClick={() => setNow(scenario)}>Start over</Button>
    </>
  );
}

/** Shows 15,000,000 but can be edited as plain digits. */
function NumberInput({ value, onChange }: { value: number; onChange: (value: number) => void }) {
  const [typed, setTyped] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const editing = typed !== null;
  // Removing the commas loses the selection, and typing would then add to the old number
  useLayoutEffect(() => { if (editing) input.current?.select(); }, [editing]);
  return (
    <input ref={input} inputMode="decimal" value={typed ?? value.toLocaleString(undefined, { maximumFractionDigits: 2 })}
      onFocus={() => setTyped(String(value))} onBlur={() => setTyped(null)}
      onChange={(e) => {
        const text = e.target.value.replace(/[^\d.]/g, "");
        setTyped(text);
        onChange(Number(text) || 0);
      }}
      className="mt-1.5 w-full rounded-xl border border-line bg-white px-4 py-3 font-normal tabular-nums outline-none focus:border-forest focus:ring-1 focus:ring-forest" />
  );
}

import type { AgentTask } from "./api";
import { describe, expect, it } from "vitest";
import { citedSources, duration, shortDate, splitCitations, toCsv } from "./format";

describe("format", () => {
  it("shows durations", () => {
    expect(duration(4200)).toBe("4s");
    expect(duration(125000)).toBe("2m 05s");
    expect(duration(undefined)).toBe("—");
  });

  it("names recent days", () => {
    const now = new Date();
    expect(shortDate(now.toISOString())).toBe("Today");
    now.setDate(now.getDate() - 1);
    expect(shortDate(now.toISOString())).toBe("Yesterday");
    expect(shortDate("2020-03-05T12:00:00Z")).toContain("2020");
  });

  it("splits citations from text", () => {
    expect(splitCitations("Up [2][5]. In [x]")).toEqual([
      { text: "Up " }, { source: 2 }, { source: 5 }, { text: ". In [x]" },
    ]);
  });

  it("finds the sources a report uses", () => {
    const task = { output: { findings: [{ claim: "x", source_ids: [7] }] } } as AgentTask;
    expect(citedSources({ executive_summary: "Up [2][5]" }, [task, {} as AgentTask])).toEqual(new Set([2, 5, 7]));
  });

  it("escapes CSV cells, including formulas", () => {
    const csv = toCsv([{ id: "1", query: '=HYPERLINK("x")', status: "completed", stage: "done", created_at: "2026" }]);
    expect(csv.split("\r\n")[1]).toContain(`"'=HYPERLINK(""x"")"`);
  });
});

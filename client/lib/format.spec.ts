import { describe, expect, it } from "vitest";
import { duration, splitCitations, toCsv } from "./format";

describe("format", () => {
  it("shows durations", () => {
    expect(duration(4200)).toBe("4s");
    expect(duration(125000)).toBe("2m 05s");
    expect(duration(undefined)).toBe("—");
  });

  it("splits citations from text", () => {
    expect(splitCitations("Up [2][5]. In [x]")).toEqual([
      { text: "Up " }, { source: 2 }, { source: 5 }, { text: ". In [x]" },
    ]);
  });

  it("escapes CSV cells, including formulas", () => {
    const csv = toCsv([{ id: "1", query: '=HYPERLINK("x")', status: "completed", stage: "done", created_at: "2026" }]);
    expect(csv.split("\r\n")[1]).toContain(`"'=HYPERLINK(""x"")"`);
  });
});

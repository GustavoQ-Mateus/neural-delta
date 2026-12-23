import { existsSync, readFileSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { validateLap } from "./validate-lap";

const SIZE_LIMIT_BYTES = 1000 * 1000;
const PUBLISHED = fileURLToPath(new URL("../../../public/track/lap.json", import.meta.url));
const published = existsSync(PUBLISHED);

if (!published) {
  console.warn("web/public/track/lap.json does not exist: the exported lap checks are skipped (CA-11).");
}

describe.skipIf(!published)("exported lap in web/public/track", () => {
  const read = () => readFileSync(PUBLISHED, "utf8");

  it("matches the contract, which has no field for the driver or the team", () => {
    const validation = validateLap(JSON.parse(read()));

    expect(validation.valid ? [] : validation.problems).toEqual([]);
  });

  it("is not the test fixture", () => {
    expect(read()).not.toMatch(/test.?fixture/i);
  });

  it("stays under 1 MB", () => {
    expect(statSync(PUBLISHED).size).toBeLessThan(SIZE_LIMIT_BYTES);
  });
});

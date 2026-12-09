import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { buildTestFixture } from "../fixtures/test-fixture-scene";
import { parseCar } from "./load-scene";
import { MODES } from "./scene-types";
import { validateScene } from "./validate-scene";

const SIZE_LIMIT_BYTES = 10 * 1000 * 1000;
const FIXTURE_BUILD_TIMEOUT_MS = 30 * 1000;
const PUBLISHED = fileURLToPath(new URL("../../../public/aero", import.meta.url));
const published = existsSync(join(PUBLISHED, "scene.json"));

if (!published) {
  console.warn("web/public/aero/scene.json does not exist yet: the published scene checks are skipped (CA-14).");
}

function filesUnder(directory: string): string[] {
  return readdirSync(directory, { recursive: true, encoding: "utf8" })
    .map((name) => join(directory, name))
    .filter((path) => statSync(path).isFile());
}

describe("scene size budget", () => {
  it("heaviest test fixture stays inside the 10 MB limit it simulates", { timeout: FIXTURE_BUILD_TIMEOUT_MS }, () => {
    const { files } = buildTestFixture({ stress: true });

    const total = [...files.values()].reduce((sum, content) => sum + content.byteLength, 0);

    expect(total).toBeLessThanOrEqual(SIZE_LIMIT_BYTES);
    expect(total).toBeGreaterThan(SIZE_LIMIT_BYTES * 0.8);
  });
});

describe.skipIf(!published)("published scene in web/public/aero", () => {
  const read = () => validateScene(JSON.parse(readFileSync(join(PUBLISHED, "scene.json"), "utf8")));

  it("files add up to at most 10 MB", () => {
    const total = filesUnder(PUBLISHED).reduce((sum, path) => sum + statSync(path).size, 0);

    expect(total).toBeLessThanOrEqual(SIZE_LIMIT_BYTES);
  });

  it("scene.json follows the contract", () => {
    const validation = read();

    expect(validation.valid ? [] : validation.problems).toEqual([]);
  });

  it("is not the test fixture", () => {
    const content = filesUnder(PUBLISHED).map((path) => readFileSync(path, "latin1"));

    expect(content.some((text) => /test.?fixture/i.test(text))).toBe(false);
  });

  it.each(MODES)("car of %s matches its hash and carries the pressure map", async (mode) => {
    const validation = read();
    if (!validation.valid) {
      throw new Error("scene.json does not follow the contract");
    }
    const { path, sha256 } = validation.scene.modes[mode].geometry;
    const content = readFileSync(join(PUBLISHED, path));

    expect(createHash("sha256").update(content).digest("hex")).toBe(sha256);
    await expect(parseCar(new Uint8Array(content).buffer)).resolves.toBeDefined();
  });
});

import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { gapAt, timingOf } from "../model/lap-timing";
import { toMillis } from "../model/units";
import { DRIVER_IDS } from "./session-types";
import { validateSession } from "./validate-session";

const published = (name: string) => fileURLToPath(new URL(`../../../public/track/${name}`, import.meta.url));
const LAP = published("lap.json");
const SESSION = published("session.json");
const exported = existsSync(LAP) && existsSync(SESSION);

if (!exported) {
  console.warn("web/public/track/session.json does not exist: the exported session checks are skipped (CA-20).");
}

describe.skipIf(!exported)("exported session in web/public/track", () => {
  const lap = () => JSON.parse(readFileSync(LAP, "utf8"));
  const session = () => {
    const validation = validateSession(JSON.parse(readFileSync(SESSION, "utf8")), lap());
    if (validation.status !== "valid") {
      throw new Error(JSON.stringify(validation));
    }

    return validation.session;
  };

  it("matches the contract and lap.json, with no field for the driver or the team", () => {
    expect(session().drivers.map(({ id }) => id)).toEqual(DRIVER_IDS);
  });

  it("is not the test fixture", () => {
    expect(readFileSync(SESSION, "utf8")).not.toMatch(/test.?fixture/i);
  });

  it("ends every comparison at the difference between the official lap times", () => {
    const [reference, ...others] = session().drivers;
    const { length } = lap().track;

    const gaps = others.map((other) =>
      toMillis(gapAt(timingOf(reference.lap, length), timingOf(other.lap, length), length)),
    );

    expect(gaps).toEqual(others.map((other) => toMillis(other.lap.lap_time) - toMillis(reference.lap.lap_time)));
  });
});

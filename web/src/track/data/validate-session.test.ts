import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import type { SessionLaps } from "./session-types";
import { validateSession } from "./validate-session";

const trackLap = buildTestFixtureLap();

const broken = (change: (session: SessionLaps) => void): SessionLaps => {
  const session = structuredClone(buildTestFixtureSession(trackLap));
  change(session);

  return session;
};

describe("validateSession", () => {
  it.each([8, 2])("accepts a session of %i drivers that agrees with the lap", (drivers) => {
    const session = buildTestFixtureSession(trackLap, drivers);

    expect(validateSession(session, trackLap)).toEqual({ status: "valid", session });
  });

  it.each(["name", "number", "acronym", "team"])("rejects a driver carrying a %s", (field) => {
    const session = broken(({ drivers }) => Object.assign(drivers[0], { [field]: "any" }));

    expect(validateSession(session, trackLap).status).toBe("invalid");
  });

  it("reports a session built from another data manifest as foreign", () => {
    const session = broken(({ provenance }) => {
      provenance.data_manifest_sha256 = "f".repeat(64);
    });

    expect(validateSession(session, trackLap)).toEqual({ status: "foreign" });
  });

  it.each<[string, (session: SessionLaps) => void]>([
    ["drivers out of identifier order", ({ drivers }) => void (drivers[1].id = "C")],
    ["drivers out of lap time order", ({ drivers }) => void (drivers[1].lap.lap_time = 999)],
    ["another lap time for the first driver", ({ drivers }) => void (drivers[0].lap.lap_time -= 0.001)],
    ["another sector time for the first driver", ({ drivers }) => void (drivers[0].lap.sector_times[0] += 0.001)],
    ["another compound for the first driver", ({ drivers }) => void (drivers[0].lap.compound = "HARD")],
    ["another session date than the lap", ({ session }) => void (session.date = "2023-01-02")],
    ["distances that differ between drivers", ({ drivers }) => void (drivers[1].lap.samples[3].distance += 1)],
    ["a step that is not constant", ({ drivers }) => drivers.forEach(({ lap }) => void (lap.samples[3].distance += 1))],
    [
      "a step longer than 10 m",
      ({ drivers }) =>
        drivers.forEach(({ lap }) => {
          lap.samples = lap.samples.filter((_, index) => index % 2 === 0);
        }),
    ],
    [
      "a sample beyond the end of the track",
      ({ drivers }) =>
        drivers.forEach(({ lap }) => {
          const last = lap.samples[lap.samples.length - 1];
          lap.samples.push({ ...last, distance: last.distance + 8, time: last.time + 0.001 });
        }),
    ],
    ["a time that does not increase", ({ drivers }) => void (drivers[1].lap.samples[4].time = 0)],
    ["a sample after the lap ended", ({ drivers }) => void (drivers[1].lap.samples.at(-1)!.time = 999)],
    ["a stint that ends before it starts", ({ drivers }) => void (drivers[1].stints[0].first_lap = 90)],
    ["a best sector slower than a driver's", ({ session }) => void (session.best_sector_times[0] += 10)],
  ])("rejects %s", (_, change) => {
    expect(validateSession(broken(change), trackLap).status).toBe("invalid");
  });
});

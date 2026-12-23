import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import type { Weather, Driver, DriverLap, SessionInfo, SessionLaps, SessionSample, Stint } from "./session-types";
import { DRIVER_IDS, STINT_COMPOUNDS } from "./session-types";
import schemaCopy from "./session-laps.schema.json";
import { COMPOUNDS, SESSIONS } from "./lap-types";

type ObjectSchema = { required: string[]; properties: Record<string, unknown> };
type Keys<Shape> = Record<keyof Shape, true>;

const CONTRACT = new URL("../../../../docs/contratos/session-laps.schema.json", import.meta.url);
const definitions = schemaCopy.$defs;

const sessionLaps: Keys<SessionLaps> = {
  schema_version: true,
  provenance: true,
  credits: true,
  session: true,
  drivers: true,
};
const session: Keys<SessionInfo> = { season: true, date: true, id: true, best_sector_times: true, weather: true };
const weather: Keys<Weather> = { air_temperature: true, track_temperature: true, humidity: true, wind_speed: true };
const driver: Keys<Driver> = { id: true, lap: true, stints: true };
const lap: Keys<DriverLap> = { number: true, compound: true, lap_time: true, sector_times: true, samples: true };
const stint: Keys<Stint> = { compound: true, first_lap: true, last_lap: true, tyre_age_at_end: true };
const sample: Keys<SessionSample> = {
  distance: true,
  time: true,
  speed: true,
  throttle: true,
  brake: true,
  gear: true,
  interpolated: true,
};

const OBJECTS: [string, Record<string, true>, ObjectSchema][] = [
  ["SessionLaps", sessionLaps, schemaCopy],
  ["SessionInfo", session, definitions.session],
  ["Weather", weather, definitions.weather],
  ["Driver", driver, definitions.driver],
  ["DriverLap", lap, definitions.lap],
  ["Stint", stint, definitions.stint],
  ["SessionSample", sample, definitions.sample],
];

describe("session laps contract", () => {
  it("schema copy used by the web has the same content as the contract", () => {
    const contract: unknown = JSON.parse(readFileSync(CONTRACT, "utf8"));

    expect(schemaCopy).toStrictEqual(contract);
  });

  it.each(OBJECTS)("type %s declares exactly the properties of the contract, all required", (_, type, schema) => {
    const declared = Object.keys(type).sort();

    expect(Object.keys(schema.properties).sort()).toEqual(declared);
    expect([...schema.required].sort()).toEqual(declared);
  });

  it("drivers, sessions and compounds match the contract", () => {
    expect(definitions.driver.properties.id.enum).toEqual([...DRIVER_IDS]);
    expect(definitions.session.properties.id.enum).toEqual([...SESSIONS]);
    expect(definitions.lap.properties.compound.enum).toEqual([...COMPOUNDS]);
    expect(definitions.stint.properties.compound.enum).toEqual([...STINT_COMPOUNDS]);
  });
});

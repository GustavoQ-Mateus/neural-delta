import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  COMPOUNDS,
  SESSIONS,
  TRACK_IDS,
  type Credit,
  type Lap,
  type Provenance,
  type Sample,
  type Track,
  type TrackLap,
} from "./lap-types";
import schemaCopy from "./track-lap.schema.json";

type ObjectSchema = { required: string[]; properties: Record<string, unknown> };
type Keys<Shape> = Record<keyof Shape, true>;

const CONTRACT = new URL("../../../../docs/contratos/track-lap.schema.json", import.meta.url);
const definitions = schemaCopy.$defs;

const trackLap: Keys<TrackLap> = { schema_version: true, provenance: true, credits: true, track: true, lap: true };
const provenance: Keys<Provenance> = { data_manifest_sha256: true, generator_git_commit: true, generated_at: true };
const credit: Keys<Credit> = { name: true, url: true, license: true };
const track: Keys<Track> = {
  id: true,
  length: true,
  centerline: true,
  centerline_distance: true,
  left_boundary: true,
  right_boundary: true,
  minimum_curvature_line: true,
};
const lap: Keys<Lap> = {
  season: true,
  date: true,
  session: true,
  compound: true,
  lap_time: true,
  sector_times: true,
  samples: true,
};
const sample: Keys<Sample> = {
  distance: true,
  speed: true,
  throttle: true,
  brake: true,
  gear: true,
  interpolated: true,
};

const OBJECTS: [string, Record<string, true>, ObjectSchema][] = [
  ["TrackLap", trackLap, schemaCopy],
  ["Provenance", provenance, definitions.provenance],
  ["Credit", credit, definitions.credit],
  ["Track", track, definitions.track],
  ["Lap", lap, definitions.lap],
  ["Sample", sample, definitions.sample],
];

describe("track lap contract", () => {
  it("schema copy used by the web has the same content as the contract", () => {
    const contract: unknown = JSON.parse(readFileSync(CONTRACT, "utf8"));

    expect(schemaCopy).toStrictEqual(contract);
  });

  it.each(OBJECTS)("type %s declares exactly the properties of the contract, all required", (_, type, schema) => {
    const declared = Object.keys(type).sort();

    expect(Object.keys(schema.properties).sort()).toEqual(declared);
    expect([...schema.required].sort()).toEqual(declared);
  });

  it("track ids, sessions and compounds match the contract", () => {
    expect(definitions.track.properties.id.enum).toEqual([...TRACK_IDS]);
    expect(definitions.lap.properties.session.enum).toEqual([...SESSIONS]);
    expect(definitions.lap.properties.compound.enum).toEqual([...COMPOUNDS]);
  });
});

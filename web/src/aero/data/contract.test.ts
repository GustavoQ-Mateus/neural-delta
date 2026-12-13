import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import schemaCopy from "./aero-scene.schema.json";
import {
  MODES,
  ORIGINS,
  PRESSURE_ATTRIBUTE,
  type AeroScene,
  type CfdRun,
  type ForcePoint,
  type GeometryFile,
  type PressureMap,
  type Provenance,
  type Reference,
  type SceneMode,
  type Streamline,
  type Streamlines,
  type Wake,
} from "./scene-types";

type ObjectSchema = { required: string[]; properties: Record<string, unknown> };
type Keys<Shape> = Record<keyof Shape, true>;

const CONTRACT = new URL("../../../../docs/contratos/aero-scene.schema.json", import.meta.url);
const definitions = schemaCopy.$defs;
const modeProperties = definitions.mode.properties;

const scene: Keys<AeroScene> = {
  schema_version: true,
  provenance: true,
  reference: true,
  modes: true,
  mode_transition_seconds: true,
};
const provenance: Keys<Provenance> = {
  regulation_edition: true,
  geometry_version: true,
  generator_git_commit: true,
  generated_at: true,
};
const reference: Keys<Reference> = { reference_area: true, reference_speed: true, air_density: true };
const sceneMode: Keys<SceneMode> = {
  geometry: true,
  lift_coefficient: true,
  drag_coefficient: true,
  force_curve: true,
  streamlines: true,
  pressure_map: true,
  wake: true,
  cfd: true,
};
const geometryFile: Keys<GeometryFile> = { path: true, sha256: true };
const forcePoint: Keys<ForcePoint> = { speed: true, downforce: true, drag: true };
const streamline: Keys<Streamline> = { points: true, speed_ratio: true };
const streamlines: Keys<Streamlines> = { origin: true, lines: true };
const pressureMap: Keys<PressureMap> = { origin: true, attribute: true, minimum: true, maximum: true };
const wake: Keys<Wake> = {
  origin: true,
  z: true,
  x_range: true,
  y_range: true,
  columns: true,
  rows: true,
  speed_ratio: true,
};
const cfdRun: Keys<CfdRun> = {
  mlflow_run_id: true,
  openfoam_version: true,
  mesh_cell_count: true,
  result_sha256: true,
};

const OBJECTS: [string, Record<string, true>, ObjectSchema][] = [
  ["AeroScene", scene, schemaCopy],
  ["Provenance", provenance, definitions.provenance],
  ["Reference", reference, definitions.reference],
  ["SceneMode", sceneMode, definitions.mode],
  ["GeometryFile", geometryFile, modeProperties.geometry],
  ["ForcePoint", forcePoint, modeProperties.force_curve.items],
  ["Streamline", streamline, definitions.streamline],
  ["Streamlines", streamlines, modeProperties.streamlines],
  ["PressureMap", pressureMap, modeProperties.pressure_map],
  ["Wake", wake, modeProperties.wake],
  ["CfdRun", cfdRun, modeProperties.cfd],
];

describe("aero scene contract", () => {
  it("schema copy used by the web has the same content as the contract", () => {
    const contract: unknown = JSON.parse(readFileSync(CONTRACT, "utf8"));

    expect(schemaCopy).toStrictEqual(contract);
  });

  it.each(OBJECTS)("type %s declares exactly the properties of the contract, all required", (_, type, schema) => {
    const declared = Object.keys(type).sort();

    expect(Object.keys(schema.properties).sort()).toEqual(declared);
    expect([...schema.required].sort()).toEqual(declared);
  });

  it("modes, origins and the pressure attribute match the contract", () => {
    expect(schemaCopy.properties.modes.required).toEqual([...MODES]);
    expect(definitions.origin.enum).toEqual([...ORIGINS]);
    expect(modeProperties.pressure_map.properties.attribute.const).toBe(PRESSURE_ATTRIBUTE);
  });
});

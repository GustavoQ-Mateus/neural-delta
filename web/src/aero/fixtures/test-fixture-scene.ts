import { createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import type { AeroScene, ForcePoint, Mode, SceneMode, Streamline } from "../data/scene-types";

type Vector = [number, number, number];
type Mesh = { positions: number[]; normals: number[]; pressures: number[] };
type Detail = { subdivisions: number; lineColumns: number; lineRows: number; linePoints: number; wheelSides: number };

export type TestFixture = { scene: AeroScene; files: Map<string, Uint8Array> };

const SMALL: Detail = { subdivisions: 4, lineColumns: 9, lineRows: 6, linePoints: 70, wheelSides: 28 };
const STRESS: Detail = { subdivisions: 14, lineColumns: 22, lineRows: 13, linePoints: 200, wheelSides: 96 };

const MARK = "TEST FIXTURE, synthetic data, not a CFD run";
const ZERO_HASH = "0".repeat(64);
const AIR_DENSITY = 1.2;
const REFERENCE_AREA = 1.5;
const REFERENCE_SPEED = 70;
const CURVE_STEP = 5;
const CURVE_END = 100;
const PRESSURE_MINIMUM = -2.4;
const PRESSURE_MAXIMUM = 1;

const SETUPS: Record<Mode, { frontFlap: number; rearFlap: number; lift: number; drag: number; name: string }> = {
  CORNER_MODE: { frontFlap: 18, rearFlap: 32, lift: -3, drag: 1.15, name: "corner" },
  STRAIGHT_MODE: { frontFlap: 4, rearFlap: 4, lift: -1.9, drag: 0.7, name: "straight" },
};

export function buildTestFixture({ stress = false } = {}): TestFixture {
  const detail = stress ? STRESS : SMALL;
  const files = new Map<string, Uint8Array>();
  const modes = Object.fromEntries(
    (Object.keys(SETUPS) as Mode[]).map((mode) => {
      const path = `test-fixture-${SETUPS[mode].name}.glb`;
      const glb = encodeGlb(buildCar(SETUPS[mode], detail));
      files.set(path, glb);

      return [mode, buildMode(mode, detail, path, createHash("sha256").update(glb).digest("hex"))];
    }),
  ) as Record<Mode, SceneMode>;

  const scene: AeroScene = {
    schema_version: "1.0.0",
    provenance: {
      regulation_edition: MARK,
      geometry_version: "test-fixture",
      generator_git_commit: "0".repeat(40),
      generated_at: "2000-01-01T00:00:00Z",
    },
    reference: { reference_area: REFERENCE_AREA, reference_speed: REFERENCE_SPEED, air_density: AIR_DENSITY },
    modes,
    mode_transition_seconds: 0.4,
  };
  files.set("scene.json", new TextEncoder().encode(JSON.stringify(scene)));

  return { scene, files };
}

function buildMode(mode: Mode, detail: Detail, path: string, sha256: string): SceneMode {
  const { lift, drag } = SETUPS[mode];

  return {
    geometry: { path, sha256 },
    lift_coefficient: lift,
    drag_coefficient: drag,
    force_curve: buildForceCurve(lift, drag),
    streamlines: { origin: "illustration", lines: buildStreamlines(detail, Math.abs(lift) / 3) },
    pressure_map: {
      origin: "illustration",
      attribute: "_PRESSURE_COEFFICIENT",
      minimum: PRESSURE_MINIMUM,
      maximum: PRESSURE_MAXIMUM,
    },
    wake: buildWake(drag),
    cfd: { mlflow_run_id: "test-fixture", openfoam_version: MARK, mesh_cell_count: 1, result_sha256: ZERO_HASH },
  };
}

function buildForceCurve(lift: number, drag: number): ForcePoint[] {
  return Array.from({ length: CURVE_END / CURVE_STEP + 1 }, (_, index) => {
    const speed = index * CURVE_STEP;
    const load = 0.5 * AIR_DENSITY * speed * speed * REFERENCE_AREA;

    return { speed, downforce: round(-load * lift, 1), drag: round(load * drag, 1) };
  });
}

function buildStreamlines({ lineColumns, lineRows, linePoints }: Detail, strength: number): Streamline[] {
  return Array.from({ length: lineColumns * lineRows }, (_, index) => {
    const seedX = -1.25 + (2.5 * (index % lineColumns)) / (lineColumns - 1);
    const seedY = -0.02 + (1.45 * Math.floor(index / lineColumns)) / (lineRows - 1);
    const points: number[] = [];
    const ratios: number[] = [];

    for (let step = 0; step < linePoints; step += 1) {
      const z = 4.2 - (10.2 * step) / (linePoints - 1);
      const body = Math.exp(-((z / 2.4) ** 4));
      const radius = Math.hypot(seedX / 1.15, (seedY - 0.3) / 0.75);
      const push = body * Math.max(0, 1.15 - radius) * 0.75;
      const behind = z < -2.5 ? Math.exp((z + 2.5) / 3.5) : 0;
      const upwash = behind * Math.exp(-(radius ** 2)) * 0.35 * strength;
      const x = seedX * (1 + push * 0.6);
      const y = Math.max(-0.04, seedY + push * (seedY > 0.3 ? 0.7 : -0.2) + upwash);
      const deficit = behind * Math.exp(-((radius / 0.8) ** 2)) * 0.75 * Math.sqrt(strength);
      const squeeze = body * Math.exp(-(((radius - 0.9) / 0.35) ** 2)) * 0.4 * strength;
      const nose = Math.exp(-(((z - 2.9) / 0.35) ** 2)) * Math.exp(-((radius / 0.6) ** 2)) * 0.6;

      points.push(round(x, 3), round(y, 3), round(z, 3));
      ratios.push(round(Math.max(0.05, 1 + squeeze - deficit - nose), 3));
    }

    return { points, speed_ratio: ratios };
  });
}

function buildWake(drag: number): SceneMode["wake"] {
  const columns = 64;
  const rows = 40;
  const x: [number, number] = [-1.6, 1.6];
  const y: [number, number] = [-0.05, 1.8];
  const speedRatio = Array.from({ length: rows * columns }, (_, index) => {
    const atX = x[0] + ((x[1] - x[0]) * (index % columns)) / (columns - 1);
    const atY = y[0] + ((y[1] - y[0]) * Math.floor(index / columns)) / (rows - 1);
    const core = Math.exp(-((atX / 0.8) ** 4) - ((atY - 0.55) / 0.55) ** 2);

    return round(Math.max(0.05, 1 - 0.65 * Math.sqrt(drag / 1.15) * core), 3);
  });

  return { origin: "illustration", z: -3.6, x_range: x, y_range: y, columns, rows, speed_ratio: speedRatio };
}

function buildCar(setup: { frontFlap: number; rearFlap: number }, detail: Detail): Mesh {
  const mesh: Mesh = { positions: [], normals: [], pressures: [] };
  const parts: [Vector, Vector, number][] = [
    [[0, 0.07, -0.2], [1.4, 0.05, 3.2], 0],
    [[0, 0.32, -0.45], [0.72, 0.44, 1.9], 0],
    [[0, 0.3, 1.15], [0.42, 0.3, 1.4], 4],
    [[0, 0.23, 2.15], [0.22, 0.17, 0.8], 9],
    [[0, 0.66, -0.6], [0.26, 0.3, 0.9], -8],
    [[0, 0.5, -1.65], [0.2, 0.2, 0.7], -10],
    [[0, 0.1, 2.6], [1.9, 0.035, 0.34], 3],
    [[0, 0.17, 2.34], [1.8, 0.03, 0.22], setup.frontFlap],
    [[0.95, 0.17, 2.5], [0.025, 0.24, 0.55], 0],
    [[-0.95, 0.17, 2.5], [0.025, 0.24, 0.55], 0],
    [[0, 0.86, -2.35], [1.05, 0.04, 0.34], 9],
    [[0, 0.98, -2.55], [1.05, 0.03, 0.22], setup.rearFlap],
    [[0.54, 0.76, -2.4], [0.025, 0.48, 0.6], 0],
    [[-0.54, 0.76, -2.4], [0.025, 0.48, 0.6], 0],
    [[0.12, 0.55, -2.3], [0.03, 0.55, 0.16], -12],
    [[-0.12, 0.55, -2.3], [0.03, 0.55, 0.16], -12],
  ];

  parts.forEach(([center, size, pitch]) => addBox(mesh, center, size, pitch, detail.subdivisions));
  [1.75, -1.65].forEach((z) => {
    [0.78, -0.78].forEach((x) => addWheel(mesh, [x, 0.31, z], 0.36, 0.34, detail.wheelSides));
  });

  return mesh;
}

function addBox(mesh: Mesh, center: Vector, size: Vector, pitchDegrees: number, subdivisions: number): void {
  const pitch = (pitchDegrees * Math.PI) / 180;
  const rotate = ([x, y, z]: Vector): Vector => [
    x,
    y * Math.cos(pitch) - z * Math.sin(pitch),
    y * Math.sin(pitch) + z * Math.cos(pitch),
  ];

  [0, 1, 2].forEach((axis) => {
    [-1, 1].forEach((side) => {
      const normal: Vector = [0, 0, 0];
      normal[axis] = side;
      const first = (axis + 1) % 3;
      const second = (axis + 2) % 3;
      const at = (u: number, v: number): Vector => {
        const local: Vector = [0, 0, 0];
        local[axis] = (side * size[axis]) / 2;
        local[first] = (u / subdivisions - 0.5) * size[first] * side;
        local[second] = (v / subdivisions - 0.5) * size[second];
        const turned = rotate(local);

        return [turned[0] + center[0], turned[1] + center[1], turned[2] + center[2]];
      };

      for (let u = 0; u < subdivisions; u += 1) {
        for (let v = 0; v < subdivisions; v += 1) {
          const corners = [at(u, v), at(u + 1, v), at(u + 1, v + 1), at(u, v + 1)];
          addQuad(mesh, corners, rotate(normal));
        }
      }
    });
  });
}

function addWheel(mesh: Mesh, center: Vector, radius: number, width: number, sides: number): void {
  const rim = (angle: number, x: number, scale: number): Vector => [
    center[0] + x,
    center[1] + Math.sin(angle) * radius * scale,
    center[2] + Math.cos(angle) * radius * scale,
  ];

  for (let side = 0; side < sides; side += 1) {
    const from = (side / sides) * Math.PI * 2;
    const to = ((side + 1) / sides) * Math.PI * 2;
    const middle = (from + to) / 2;
    const outward: Vector = [0, Math.sin(middle), Math.cos(middle)];

    addQuad(
      mesh,
      [rim(from, width / 2, 1), rim(to, width / 2, 1), rim(to, -width / 2, 1), rim(from, -width / 2, 1)],
      outward,
    );
    [-1, 1].forEach((face) => {
      const x = (face * width) / 2;
      const cap = [rim(from, x, 0.55), rim(from, x, 1), rim(to, x, 1), rim(to, x, 0.55)];
      addQuad(mesh, face > 0 ? cap : cap.reverse(), [face, 0, 0]);
    });
  }
}

function addQuad(mesh: Mesh, corners: Vector[], normal: Vector): void {
  [0, 1, 2, 0, 2, 3].forEach((index) => {
    const point = corners[index];
    mesh.positions.push(...point);
    mesh.normals.push(...normal);
    mesh.pressures.push(pressureAt(point, normal));
  });
}

function pressureAt([, y, z]: Vector, [, up, forward]: Vector): number {
  const stagnation = Math.max(0, forward) ** 2 * (0.5 + 0.5 * Math.exp(-(((z - 2) / 1.8) ** 2)));
  const suction = Math.max(0, -up) * (y < 0.2 ? 1.2 + 1.2 * Math.exp(-(((z - 0.6) / 1.2) ** 2)) : 0.9);
  const loading = Math.max(0, up) * (y > 0.75 || z > 2.2 ? 0.9 : -0.35 * Math.exp(-(((y - 0.8) / 0.4) ** 2)));
  const base = Math.max(0, -forward) * 0.35;
  const value = stagnation - suction + loading - base - 0.1;

  return Math.min(PRESSURE_MAXIMUM, Math.max(PRESSURE_MINIMUM, value));
}

function encodeGlb(mesh: Mesh): Uint8Array {
  const arrays = [mesh.positions, mesh.normals, mesh.pressures].map((values) => new Float32Array(values));
  const count = mesh.pressures.length;
  let offset = 0;
  const bufferViews = arrays.map((array) => {
    const view = { buffer: 0, byteOffset: offset, byteLength: array.byteLength, target: 34962 };
    offset += array.byteLength;

    return view;
  });
  const bounds = [0, 1, 2].map((axis) => extremes(arrays[0], axis));
  const json = {
    asset: { version: "2.0", generator: MARK },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0, name: "test-fixture-car" }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0, NORMAL: 1, _PRESSURE_COEFFICIENT: 2 } }] }],
    buffers: [{ byteLength: offset }],
    bufferViews,
    accessors: [
      {
        bufferView: 0,
        componentType: 5126,
        count,
        type: "VEC3",
        min: bounds.map(([low]) => low),
        max: bounds.map(([, high]) => high),
      },
      { bufferView: 1, componentType: 5126, count, type: "VEC3" },
      { bufferView: 2, componentType: 5126, count, type: "SCALAR" },
    ],
  };

  return packGlb(
    new TextEncoder().encode(JSON.stringify(json)),
    Buffer.concat(arrays.map((array) => new Uint8Array(array.buffer))),
  );
}

function packGlb(json: Uint8Array, binary: Uint8Array): Uint8Array {
  const jsonLength = Math.ceil(json.length / 4) * 4;
  const binaryLength = Math.ceil(binary.length / 4) * 4;
  const total = 12 + 8 + jsonLength + 8 + binaryLength;
  const glb = new Uint8Array(total);
  const view = new DataView(glb.buffer);

  view.setUint32(0, 0x46546c67, true);
  view.setUint32(4, 2, true);
  view.setUint32(8, total, true);
  view.setUint32(12, jsonLength, true);
  view.setUint32(16, 0x4e4f534a, true);
  glb.fill(0x20, 20, 20 + jsonLength);
  glb.set(json, 20);
  view.setUint32(20 + jsonLength, binaryLength, true);
  view.setUint32(24 + jsonLength, 0x004e4942, true);
  glb.set(binary, 28 + jsonLength);

  return glb;
}

function extremes(values: Float32Array, axis: number): [number, number] {
  let low = Infinity;
  let high = -Infinity;
  for (let index = axis; index < values.length; index += 3) {
    low = Math.min(low, values[index]);
    high = Math.max(high, values[index]);
  }

  return [low, high];
}

function round(value: number, decimals: number): number {
  return Number(value.toFixed(decimals));
}

function writeTestFixture(directory: string, stress: boolean): void {
  const target = resolve(directory);
  const published = fileURLToPath(new URL("../../../public", import.meta.url));
  if (target === published || target.startsWith(published + sep)) {
    throw new Error("Test data never goes into web/public.");
  }

  mkdirSync(target, { recursive: true });
  buildTestFixture({ stress }).files.forEach((content, name) => writeFileSync(join(target, name), content));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [directory, option] = process.argv.slice(2);
  if (!directory) {
    throw new Error("Usage: node src/aero/fixtures/test-fixture-scene.ts <directory outside web/public> [--stress]");
  }
  writeTestFixture(directory, option === "--stress");
}

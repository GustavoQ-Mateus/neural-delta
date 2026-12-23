import { mkdirSync, writeFileSync } from "node:fs";
import { join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import type { Point, Sample, TrackLap } from "../data/lap-types";

type Arc = { point: Point; distance: number };
type Loop = { points: Point[]; distances: number[]; length: number };

const MARK = "TEST FIXTURE, synthetic data, not a real track or lap";
const ZERO_HASH = "0".repeat(64);
const SHAPE_RADIUS = 516;
const SHAPE_STRETCH = 1.25;
const SHAPE_POINTS = 4000;
const CENTERLINE_STEP = 5;
const SAMPLE_STEP = 10;
const WIDTH_MEAN = 12;
const WIDTH_SWING = 3;
const LINE_OFFSET_SHARE = 0.35;
const TOP_SPEED = 88;
const LATERAL_ACCELERATION = 18;
const DRIVE_ACCELERATION = 9;
const BRAKE_DECELERATION = 28;
const SPEED_TOLERANCE = 0.5;
const CORNER_THROTTLE = 0.6;
const FIRST_GEAR_KMH = 60;
const GEAR_SPAN_KMH = 40;
const TOP_GEAR = 8;
const GAP_START_SHARE = 0.42;
const GAP_LENGTH = 70;
const SECTORS = 3;
const KMH = 3.6;

export function buildTestFixtureLap(): TrackLap {
  const loop = resample(shape(), CENTERLINE_STEP);
  const normals = leftNormals(loop.points);
  const widths = loop.points.map((_, index) => WIDTH_MEAN + WIDTH_SWING * Math.sin(wave(index, loop, 2)));
  const speeds = speedProfile(loop);
  const offset = (share: (index: number) => number) =>
    loop.points.map(([x, y], index) => {
      const [normalX, normalY] = normals[index];
      const sideways = share(index) * widths[index];

      return [round(x + normalX * sideways), round(y + normalY * sideways)];
    });
  const lapTime = travelTime(loop, speeds, 0, loop.points.length);

  return {
    schema_version: "1.0.0",
    provenance: {
      data_manifest_sha256: ZERO_HASH,
      generator_git_commit: "0".repeat(40),
      generated_at: "2000-01-01T00:00:00Z",
    },
    credits: [{ name: MARK, url: "https://example.com/test-fixture", license: "MIT" }],
    track: {
      id: "interlagos",
      length: round(loop.length),
      centerline: loop.points.map(([x, y]) => [round(x), round(y)]),
      centerline_distance: loop.distances.map(round),
      left_boundary: offset(() => 0.5),
      right_boundary: offset(() => -0.5),
      minimum_curvature_line: offset((index) => LINE_OFFSET_SHARE * Math.sin(wave(index, loop, 3))),
    },
    lap: {
      season: 2023,
      date: "2023-01-01",
      session: "practice_1",
      compound: "SOFT",
      lap_time: round(lapTime),
      sector_times: sectorTimes(loop, speeds, lapTime),
      samples: samplesOf(loop, speeds),
    },
  };
}

function shape(): Point[] {
  return Array.from({ length: SHAPE_POINTS }, (_, index) => {
    const angle = (index / SHAPE_POINTS) * 2 * Math.PI;
    const radius =
      SHAPE_RADIUS * (1 + 0.28 * Math.cos(2 * angle) + 0.16 * Math.sin(3 * angle) + 0.07 * Math.cos(5 * angle + 1));

    return [SHAPE_STRETCH * radius * Math.cos(angle), radius * Math.sin(angle)];
  });
}

function resample(points: Point[], step: number): Loop {
  const dense = measure(points);
  const count = Math.round(dense.length / step);
  const resampled: Point[] = [];
  let segment = 0;
  for (let index = 0; index < count; index += 1) {
    const target = (index * dense.length) / count;
    while (segment < points.length - 1 && dense.arcs[segment + 1].distance <= target) {
      segment += 1;
    }

    const start = dense.arcs[segment];
    const end = dense.arcs[(segment + 1) % points.length];
    const span = (segment === points.length - 1 ? dense.length : end.distance) - start.distance;
    const share = (target - start.distance) / span;
    resampled.push([0, 1].map((axis) => start.point[axis] + share * (end.point[axis] - start.point[axis])));
  }

  const loop = measure(resampled);

  return { points: resampled, distances: loop.arcs.map((arc) => arc.distance), length: loop.length };
}

function measure(points: Point[]): { arcs: Arc[]; length: number } {
  let length = 0;
  const arcs = points.map((point, index) => {
    const arc = { point, distance: length };
    length += between(point, points[(index + 1) % points.length]);

    return arc;
  });

  return { arcs, length };
}

function between([fromX, fromY]: Point, [toX, toY]: Point): number {
  return Math.hypot(toX - fromX, toY - fromY);
}

function neighbours(points: Point[], index: number): [Point, Point, Point] {
  const count = points.length;

  return [points[(index - 1 + count) % count], points[index], points[(index + 1) % count]];
}

function leftNormals(points: Point[]): Point[] {
  return points.map((_, index) => {
    const [before, , after] = neighbours(points, index);
    const span = between(before, after);

    return [-(after[1] - before[1]) / span, (after[0] - before[0]) / span];
  });
}

function wave(index: number, loop: Loop, turns: number): number {
  return (index / loop.points.length) * 2 * Math.PI * turns;
}

function curvature(points: Point[], index: number): number {
  const [before, here, after] = neighbours(points, index);
  const cross = (here[0] - before[0]) * (after[1] - before[1]) - (here[1] - before[1]) * (after[0] - before[0]);

  return Math.abs((2 * cross) / (between(before, here) * between(here, after) * between(before, after)));
}

function speedProfile(loop: Loop): number[] {
  const count = loop.points.length;
  const step = loop.length / count;
  const speeds = loop.points.map((_, index) =>
    Math.min(TOP_SPEED, Math.sqrt(LATERAL_ACCELERATION / curvature(loop.points, index))),
  );
  const reachable = (from: number, acceleration: number) => Math.sqrt(from ** 2 + 2 * acceleration * step);
  for (let turn = 1; turn < 2 * count; turn += 1) {
    speeds[turn % count] = Math.min(speeds[turn % count], reachable(speeds[(turn - 1) % count], DRIVE_ACCELERATION));
  }
  for (let turn = 2 * count - 2; turn >= 0; turn -= 1) {
    speeds[turn % count] = Math.min(speeds[turn % count], reachable(speeds[(turn + 1) % count], BRAKE_DECELERATION));
  }

  return speeds;
}

function travelTime(loop: Loop, speeds: number[], from: number, to: number): number {
  const step = loop.length / speeds.length;

  return speeds.slice(from, to).reduce((total, speed) => total + step / speed, 0);
}

function sectorTimes(loop: Loop, speeds: number[], lapTime: number): number[] {
  const size = Math.floor(speeds.length / SECTORS);
  const first = round(travelTime(loop, speeds, 0, size));
  const second = round(travelTime(loop, speeds, size, 2 * size));

  return [first, second, round(lapTime - first - second)];
}

function samplesOf(loop: Loop, speeds: number[]): Sample[] {
  const count = Math.ceil(loop.length / SAMPLE_STEP);
  const gapStart = GAP_START_SHARE * loop.length;
  const speedAt = (distance: number) => {
    const position = (distance / loop.length) * speeds.length;
    const index = Math.floor(position) % speeds.length;

    return speeds[index] + (position - Math.floor(position)) * (speeds[(index + 1) % speeds.length] - speeds[index]);
  };

  return Array.from({ length: count }, (_, index) => {
    const distance = (index * loop.length) / count;
    const speed = speedAt(distance);
    const change = speedAt(distance + SAMPLE_STEP) - speed;

    return {
      distance: round(distance),
      speed: round(speed),
      throttle: throttleFor(change),
      brake: change < -SPEED_TOLERANCE,
      gear: gearFor(speed),
      interpolated: distance >= gapStart && distance < gapStart + GAP_LENGTH,
    };
  });
}

function throttleFor(change: number): number {
  if (change < -SPEED_TOLERANCE) {
    return 0;
  }

  return change > SPEED_TOLERANCE ? 1 : CORNER_THROTTLE;
}

function gearFor(speed: number): number {
  return Math.min(TOP_GEAR, Math.max(1, 1 + Math.floor((speed * KMH - FIRST_GEAR_KMH) / GEAR_SPAN_KMH)));
}

function round(value: number): number {
  return Number(value.toFixed(3));
}

function writeTestFixtureLap(directory: string): void {
  const target = resolve(directory);
  const published = fileURLToPath(new URL("../../../public", import.meta.url));
  if (target === published || target.startsWith(published + sep)) {
    throw new Error("Test data never goes into web/public.");
  }

  mkdirSync(target, { recursive: true });
  writeFileSync(join(target, "lap.json"), JSON.stringify(buildTestFixtureLap()));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [directory] = process.argv.slice(2);
  if (!directory) {
    throw new Error("Usage: node src/track/fixtures/test-fixture-lap.ts <directory outside web/public>");
  }
  writeTestFixtureLap(directory);
}

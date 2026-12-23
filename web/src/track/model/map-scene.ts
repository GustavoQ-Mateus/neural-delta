import type { Point, Track } from "../data/lap-types";
import { ACTIVE_AERO_ZONES, CURVES, OVERTAKE } from "./interlagos";
import { placeLabels, type LabelRequest } from "./label-layout";
import { outwardNormal, outwardSide, unit } from "./map-geometry";
import { svgPath, type Projection, type Size } from "./map-projection";
import type { Sector } from "./sectors";
import { placeAt, wrapDistance, type Path } from "./track-path";

export const SECTOR_OFFSET = 14;
export const LABEL_SIZES = {
  curve: { width: 22, height: 16 },
  sector: { width: 40, height: 22 },
  overtake: { width: 70, height: 16 },
};

const AERO_OFFSET = 23;
const CROWDING_TOLERANCE = 1.5;
const RUN_STEP = 8;
const SECTOR_MARGIN = 10;
const TURN_REACH = 25;
const TICK_INNER = -9;
const TICK_OUTER = 30;
const FINISH_HALF_LENGTH = 10;
const CURVE_RADII = [20, 26, 32, 38, 46];
const OWN_STRETCH = 120;
const SECTOR_RADII = [40, 52, 66];
const OVERTAKE_RADII = [42, 54, 68];
const CURVE_SHIFTS = [0, -15, 15, -30, 30];
const SECTOR_SHIFTS = [0, -150, 150, -300, 300];
const OVERTAKE_SHIFTS = [0, -40, 40, -80, 80];
const AS_IS = { scale: 1, toScreen: (point: Point) => point, toWorld: (point: Point) => point };

export type MapLayers = { sectors: boolean; aero: boolean; overtake: boolean; calculated: boolean };
export type OvertakeKey = keyof typeof OVERTAKE;
export type MapScene = {
  road: string;
  calculated: string | null;
  finish: string;
  sectorLines: { number: number; path: string }[];
  aeroLines: string[];
  overtake: { key: OvertakeKey; tick: string; label: Point }[];
  sectorTags: { number: number; at: Point }[];
  curves: { number: number; at: Point }[];
};

type Frame = { path: Path; projection: Projection; road: Point[]; side: 1 | -1 };

export function buildMapScene(
  track: Track,
  sectors: Sector[],
  projection: Projection,
  size: Size,
  layers: MapLayers,
): MapScene {
  const road = track.centerline.map(projection.toScreen);
  const frame: Frame = { path: track, projection, road, side: outwardSide(road) };
  const runs = (span: Span, offset: number) => offsetRuns(track, projection, road, span, offset);
  const sectorRuns = layers.sectors
    ? sectors.map(({ number, from, to }) => ({
        number,
        runs: runs({ from: from + SECTOR_MARGIN, to: to - SECTOR_MARGIN }, SECTOR_OFFSET),
      }))
    : [];
  const aeroRuns = layers.aero ? ACTIVE_AERO_ZONES.map((zone) => runs(zone, AERO_OFFSET)) : [];
  const overtakeKeys = layers.overtake ? (Object.keys(OVERTAKE) as OvertakeKey[]) : [];
  const tagged = layers.sectors ? sectors : [];
  const spots = place(
    [
      ...CURVES.map((distance) => request(LABEL_SIZES.curve, aroundCurve(frame, distance))),
      ...overtakeKeys.map((key) =>
        request(LABEL_SIZES.overtake, around(frame, OVERTAKE[key], OVERTAKE_RADII, OVERTAKE_SHIFTS)),
      ),
      ...tagged.map(({ from, to }) =>
        request(LABEL_SIZES.sector, around(frame, (from + to) / 2, SECTOR_RADII, SECTOR_SHIFTS)),
      ),
    ],
    [[...road, ...[...sectorRuns.flatMap((sector) => sector.runs), ...aeroRuns.flat()].flat()], road],
    size,
  );

  return {
    road: svgPath(track.centerline, projection, true),
    calculated: layers.calculated ? svgPath(track.minimum_curvature_line, projection, true) : null,
    finish: svgPath(across(frame, 0, -FINISH_HALF_LENGTH, FINISH_HALF_LENGTH), AS_IS, false),
    sectorLines: sectorRuns.map((sector) => ({ number: sector.number, path: runsPath(sector.runs) })),
    aeroLines: aeroRuns.map(runsPath),
    overtake: overtakeKeys.map((key, index) => ({
      key,
      tick: svgPath(across(frame, OVERTAKE[key], TICK_INNER, TICK_OUTER), AS_IS, false),
      label: spots[CURVES.length + index],
    })),
    sectorTags: tagged.map(({ number }, index) => ({ number, at: spots[CURVES.length + overtakeKeys.length + index] })),
    curves: CURVES.map((_, index) => ({ number: index + 1, at: spots[index] })),
  };
}

function place(requests: LabelRequest[], obstacleSets: Point[][], canvas: Size): Point[] {
  return placeLabels(requests, obstacleSets, canvas).map((spot, index) => {
    const { candidates, width, height } = requests[index];
    const [x, y] = spot ?? candidates[0];

    return [clamp(x, width / 2, canvas.width - width / 2), clamp(y, height / 2, canvas.height - height / 2)];
  });
}

function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(maximum, Math.max(minimum, value));
}

type Span = { from: number; to: number };

export function offsetRuns(path: Path, projection: Projection, road: Point[], span: Span, offset: number): Point[][] {
  const frame: Frame = { path, projection, road, side: outwardSide(road) };
  const length = span.to > span.from ? span.to - span.from : span.to + path.length - span.from;
  const steps = Math.max(1, Math.ceil(length / (RUN_STEP / 2)));
  const clear = Math.abs(offset) - CROWDING_TOLERANCE;
  const runs: Point[][] = [[]];
  for (let step = 0; step <= steps; step += 1) {
    const [, point] = across(frame, span.from + (length * step) / steps, 0, offset);
    const crowded = road.some(([x, y]) => (x - point[0]) ** 2 + (y - point[1]) ** 2 < clear ** 2);
    if (crowded) {
      runs.push([]);
    } else {
      runs[runs.length - 1].push(point);
    }
  }

  return runs.filter((run) => run.length > 1);
}

function runsPath(runs: Point[][]): string {
  return runs.map((run) => svgPath(run, AS_IS, false)).join("");
}

function screenPlace({ path, projection }: Frame, distance: number): { point: Point; forward: Point } {
  const { point, heading } = placeAt(path, distance);

  return { point: projection.toScreen(point), forward: unit([heading[0], -heading[1]]) };
}

function across(frame: Frame, distance: number, from: number, to: number): [Point, Point] {
  const { point, forward } = screenPlace(frame, distance);
  const [normalX, normalY] = outwardNormal(forward, frame.side);
  const at = (offset: number): Point => [point[0] + normalX * offset, point[1] + normalY * offset];

  return [at(from), at(to)];
}

function around(frame: Frame, distance: number, radii: number[], shifts: number[]): Point[] {
  return shifts.flatMap((shift) =>
    [1, -1].flatMap((sign) => radii.map((radius) => across(frame, distance + shift, 0, sign * radius)[1])),
  );
}

function aroundCurve(frame: Frame, distance: number): Point[] {
  const [enteringX, enteringY] = screenPlace(frame, distance - TURN_REACH).forward;
  const [leavingX, leavingY] = screenPlace(frame, distance + TURN_REACH).forward;
  const outside = enteringX * leavingY - enteringY * leavingX >= 0 ? 1 : -1;
  const radii = CURVE_RADII.map((radius) => outside * frame.side * radius);
  const candidates = around(frame, distance, radii, CURVE_SHIFTS);
  const owned = candidates.filter((candidate) => belongs(frame, candidate, distance));

  return owned.length > 0 ? owned : candidates;
}

function belongs({ path, road, projection }: Frame, [x, y]: Point, distance: number): boolean {
  const [ownX, ownY] = projection.toScreen(placeAt(path, distance).point);
  const own = (ownX - x) ** 2 + (ownY - y) ** 2;

  return road.every(([otherX, otherY], index) => {
    const along = wrapDistance(path.centerline_distance[index] - distance, path.length);

    return Math.min(along, path.length - along) <= OWN_STRETCH || (otherX - x) ** 2 + (otherY - y) ** 2 >= own;
  });
}

function request({ width, height }: Size, candidates: Point[]): LabelRequest {
  return { width, height, candidates };
}

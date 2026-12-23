import type { Point, Sample } from "../data/lap-types";
import { speedAt } from "./samples";
import { segmentEnd, type Path } from "./track-path";
import { toKmh } from "./units";

export const SPEED_BAND_LIMITS_KMH = [130, 180, 230, 280] as const;
export const SPEED_BAND_COUNT = SPEED_BAND_LIMITS_KMH.length + 1;

export type ColoredRun = { band: number; points: Point[] };

export function speedBand(metersPerSecond: number): number {
  const kmh = toKmh(metersPerSecond);
  const above = SPEED_BAND_LIMITS_KMH.findIndex((limit) => kmh < limit);

  return above === -1 ? SPEED_BAND_LIMITS_KMH.length : above;
}

export function colorCenterline(path: Path, samples: Sample[]): ColoredRun[] {
  const { centerline, centerline_distance: distances } = path;

  return centerline.reduce<ColoredRun[]>((runs, point, index) => {
    const middle = (distances[index] + segmentEnd(path, index)) / 2;
    const band = speedBand(speedAt(samples, middle, path.length));
    const end = centerline[(index + 1) % centerline.length];
    const current = runs.at(-1);
    if (current?.band === band) {
      current.points.push(end);
    } else {
      runs.push({ band, points: [point, end] });
    }

    return runs;
  }, []);
}

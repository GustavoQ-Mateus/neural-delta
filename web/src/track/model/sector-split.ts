import type { DriverLap, SessionInfo } from "../data/session-types";
import { distanceAt, timingOf } from "./lap-timing";
import type { Sector } from "./sectors";
import { toMillis } from "./units";

const MILLISECONDS_PER_SECOND = 1000;

export function measuredSectors(lap: DriverLap, length: number): Sector[] {
  const timing = timingOf(lap, length);
  const [first, second] = lap.sector_times;
  const boundaries = [0, distanceAt(timing, first), distanceAt(timing, first + second), length];

  return lap.sector_times.map((_, index) => ({
    number: index + 1,
    from: boundaries[index],
    to: boundaries[index + 1],
  }));
}

export function sessionBestSectors(times: number[], { best_sector_times: best }: SessionInfo): boolean[] {
  return times.map((time, sector) => toMillis(time) === toMillis(best[sector]));
}

export function sectorProgress(times: number[], elapsed: number): number[] {
  return times.map((time, sector) => {
    const before = times.slice(0, sector).reduce((total, earlier) => total + toMillis(earlier), 0);

    return Math.min(toMillis(time), Math.max(0, toMillis(elapsed) - before)) / MILLISECONDS_PER_SECOND;
  });
}

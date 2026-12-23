import type { DriverLap, SessionInfo } from "../data/session-types";
import { distanceAt, timingOf } from "./lap-timing";
import type { Sector } from "./sectors";
import { toMillis } from "./units";

const MILLISECONDS_PER_SECOND = 1000;
const TENTHS_PER_SECOND = 10;
const MILLISECONDS_PER_TENTH = MILLISECONDS_PER_SECOND / TENTHS_PER_SECOND;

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

export function sectorProgress(times: number[], lapTime: number, elapsed: number): number[] {
  if (toMillis(elapsed) >= toMillis(lapTime)) {
    return times;
  }

  return times.map((time, sector) => {
    const before = times.slice(0, sector).reduce((total, earlier) => total + toMillis(earlier), 0);
    const open = sector === times.length - 1 ? toMillis(time) - 1 : toMillis(time);

    return Math.min(open, Math.max(0, toMillis(elapsed) - before)) / MILLISECONDS_PER_SECOND;
  });
}

export function runningSectorTime(spent: number, sectorTime: number): number {
  if (spent >= sectorTime) {
    return sectorTime;
  }
  const lastOpenTenth = (Math.ceil(toMillis(sectorTime) / MILLISECONDS_PER_TENTH) - 1) / TENTHS_PER_SECOND;

  return Math.min(Math.round(spent * TENTHS_PER_SECOND) / TENTHS_PER_SECOND, lastOpenTenth);
}

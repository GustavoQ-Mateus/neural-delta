import type { Driver, DriverId, SessionLaps, Stint } from "../data/session-types";
import { sessionBestSectors } from "./sector-split";
import { toMillis } from "./units";

const SHORT_AXIS_LAPS = 20;
const SHORT_AXIS_STEP = 5;
const LONG_AXIS_STEP = 10;
const MILLISECONDS_PER_SECOND = 1000;

export type ClassificationRow = {
  id: DriverId;
  position: number;
  lapTime: number;
  gap: number | null;
  interval: number | null;
  bestLap: number;
  sectors: number[];
  best: boolean[];
  stints: Stint[];
};
export type StintAxis = { max: number; ticks: number[] };
export type StintSpan = Stint & { start: number; length: number };

export function classificationOf({ session, drivers }: SessionLaps): ClassificationRow[] {
  const behind = (time: number, ahead: number) => (toMillis(time) - toMillis(ahead)) / MILLISECONDS_PER_SECOND;

  return drivers.map(({ id, lap, stints }, index) => ({
    id,
    position: index + 1,
    lapTime: lap.lap_time,
    gap: index === 0 ? null : behind(lap.lap_time, drivers[0].lap.lap_time),
    interval: index === 0 ? null : behind(lap.lap_time, drivers[index - 1].lap.lap_time),
    bestLap: lap.number,
    sectors: lap.sector_times,
    best: sessionBestSectors(lap.sector_times, session),
    stints,
  }));
}

export function stintAxisOf(drivers: Driver[]): StintAxis {
  const longest = Math.max(
    ...drivers.flatMap(({ lap, stints }) => [lap.number, ...stints.map((stint) => stint.last_lap)]),
  );
  const step = longest <= SHORT_AXIS_LAPS ? SHORT_AXIS_STEP : LONG_AXIS_STEP;
  const max = Math.ceil(longest / step) * step;

  return { max, ticks: Array.from({ length: max / step + 1 }, (_, index) => index * step) };
}

export function stintSpans(stints: Stint[], axisMax: number): StintSpan[] {
  return stints.map((stint) => ({
    ...stint,
    start: (stint.first_lap - 1) / axisMax,
    length: (stint.last_lap - stint.first_lap + 1) / axisMax,
  }));
}

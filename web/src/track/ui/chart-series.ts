import type { DriverId } from "../data/session-types";
import type { ChartRow, Run } from "../model/chart-data";

export type SeriesKey = Exclude<keyof ChartRow, "distance">;
export type Series = { key: SeriesKey; driver: DriverId | null; dashed: boolean };
export type LineChartSpec = {
  series: Series[];
  domain: [number, number];
  ticks: number[];
  step: boolean;
  difference: boolean;
  formatValue: (value: number) => string;
  formatTick: (value: number) => string;
};
export type DistanceAxis = { length: number; ticks: { at: number; label: string }[] };
export type Bands = Run[];

import type { Credit, Lap, Provenance, Sample } from "./lap-types";

export const DRIVER_IDS = ["A", "B", "C", "D", "E", "F", "G", "H"] as const;
export const STINT_COMPOUNDS = ["SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"] as const;

export type DriverId = (typeof DRIVER_IDS)[number];
export type StintCompound = (typeof STINT_COMPOUNDS)[number];
export type Weather = { air_temperature: number; track_temperature: number; humidity: number; wind_speed: number };
export type SessionInfo = {
  season: number;
  date: string;
  id: Lap["session"];
  best_sector_times: number[];
  weather: Weather;
};
export type SessionSample = Sample & { time: number };
export type DriverLap = {
  number: number;
  compound: Lap["compound"];
  lap_time: number;
  sector_times: number[];
  samples: SessionSample[];
};
export type Stint = { compound: StintCompound; first_lap: number; last_lap: number; tyre_age_at_end: number };
export type Driver = { id: DriverId; lap: DriverLap; stints: Stint[] };
export type SessionLaps = {
  schema_version: "1.0.0";
  provenance: Provenance;
  credits: Credit[];
  session: SessionInfo;
  drivers: Driver[];
};

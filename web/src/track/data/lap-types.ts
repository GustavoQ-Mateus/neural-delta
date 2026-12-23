export const TRACK_IDS = ["interlagos"] as const;
export const SESSIONS = ["practice_1", "practice_2", "practice_3", "qualifying", "race"] as const;
export const COMPOUNDS = ["SOFT", "MEDIUM", "HARD"] as const;

export type Point = number[];
export type Provenance = { data_manifest_sha256: string; generator_git_commit: string; generated_at: string };
export type Credit = { name: string; url: string; license: string };
export type Track = {
  id: (typeof TRACK_IDS)[number];
  length: number;
  centerline: Point[];
  centerline_distance: number[];
  left_boundary: Point[];
  right_boundary: Point[];
  minimum_curvature_line: Point[];
};
export type Sample = {
  distance: number;
  speed: number;
  throttle: number;
  brake: boolean;
  gear: number;
  interpolated: boolean;
};
export type Lap = {
  season: number;
  date: string;
  session: (typeof SESSIONS)[number];
  compound: (typeof COMPOUNDS)[number];
  lap_time: number;
  sector_times: number[];
  samples: Sample[];
};
export type TrackLap = {
  schema_version: "1.0.0";
  provenance: Provenance;
  credits: Credit[];
  track: Track;
  lap: Lap;
};

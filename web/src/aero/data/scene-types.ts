export const MODES = ["CORNER_MODE", "STRAIGHT_MODE"] as const;
export const ORIGINS = ["computed", "illustration"] as const;
export const PRESSURE_ATTRIBUTE = "_PRESSURE_COEFFICIENT";

export type Mode = (typeof MODES)[number];
export type Origin = (typeof ORIGINS)[number];

export type Provenance = {
  regulation_edition: string;
  geometry_version: string;
  generator_git_commit: string;
  generated_at: string;
};

export type Reference = {
  reference_area: number;
  reference_speed: number;
  air_density: number;
};

export type GeometryFile = {
  path: string;
  sha256: string;
};

export type ForcePoint = {
  speed: number;
  downforce: number;
  drag: number;
};

export type Streamline = {
  points: number[];
  speed_ratio: number[];
};

export type Streamlines = {
  origin: Origin;
  lines: Streamline[];
};

export type PressureMap = {
  origin: Origin;
  attribute: typeof PRESSURE_ATTRIBUTE;
  minimum: number;
  maximum: number;
};

export type Wake = {
  origin: Origin;
  z: number;
  x_range: [number, number];
  y_range: [number, number];
  columns: number;
  rows: number;
  speed_ratio: number[];
};

export type CfdRun = {
  mlflow_run_id: string;
  openfoam_version: string;
  mesh_cell_count: number;
  result_sha256: string;
};

export type SceneMode = {
  geometry: GeometryFile;
  lift_coefficient: number;
  drag_coefficient: number;
  force_curve: ForcePoint[];
  streamlines: Streamlines;
  pressure_map: PressureMap;
  wake: Wake;
  cfd: CfdRun;
};

export type AeroScene = {
  schema_version: "1.0.0";
  provenance: Provenance;
  reference: Reference;
  modes: Record<Mode, SceneMode>;
  mode_transition_seconds: number;
};

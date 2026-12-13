import Ajv2020 from "ajv/dist/2020";
import schema from "./aero-scene.schema.json";
import { MODES, type AeroScene, type Mode, type SceneMode } from "./scene-types";

const COORDINATES = 3;

const ajv = new Ajv2020({ formats: { "date-time": true } });
const matchesContract = ajv.compile<AeroScene>(schema);

export type SceneValidation = { valid: true; scene: AeroScene } | { valid: false; problems: string[] };

export function validateScene(value: unknown): SceneValidation {
  if (!matchesContract(value)) {
    const problems = (matchesContract.errors ?? []).map((error) => `${error.instancePath || "/"} ${error.message}`);

    return { valid: false, problems };
  }

  const problems = MODES.flatMap((mode) => inconsistencies(mode, value.modes[mode]));

  return problems.length === 0 ? { valid: true, scene: value } : { valid: false, problems };
}

function inconsistencies(name: Mode, mode: SceneMode): string[] {
  const { streamlines, wake, pressure_map: pressure, force_curve: curve } = mode;
  const checks: [boolean, string][] = [
    [
      streamlines.lines.every((line) => line.points.length === line.speed_ratio.length * COORDINATES),
      "streamlines need three coordinates per speed ratio",
    ],
    [wake.speed_ratio.length === wake.rows * wake.columns, "wake needs rows times columns speed ratios"],
    [wake.x_range[0] < wake.x_range[1] && wake.y_range[0] < wake.y_range[1], "wake ranges must increase"],
    [pressure.minimum <= pressure.maximum, "pressure minimum is above the maximum"],
    [
      curve.every((point, index) => index === 0 || point.speed > curve[index - 1].speed),
      "force curve speeds must increase",
    ],
  ];

  return checks.filter(([holds]) => !holds).map(([, problem]) => `${name}: ${problem}`);
}

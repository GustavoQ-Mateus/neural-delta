import Ajv2020 from "ajv/dist/2020";
import type { TrackLap } from "./lap-types";
import schema from "./track-lap.schema.json";

const ajv = new Ajv2020({ formats: { "date-time": true, date: true, uri: true } });
const matchesContract = ajv.compile<TrackLap>(schema);

export type LapValidation = { valid: true; trackLap: TrackLap } | { valid: false; problems: string[] };

export function validateLap(value: unknown): LapValidation {
  if (!matchesContract(value)) {
    const problems = (matchesContract.errors ?? []).map((error) => `${error.instancePath || "/"} ${error.message}`);

    return { valid: false, problems };
  }

  const problems = inconsistencies(value);

  return problems.length === 0 ? { valid: true, trackLap: value } : { valid: false, problems };
}

function inconsistencies({ track, lap }: TrackLap): string[] {
  const { length, centerline, centerline_distance: distances } = track;
  const sampleDistances = lap.samples.map((sample) => sample.distance);
  const checks: [boolean, string][] = [
    [distances.length === centerline.length, "centerline_distance needs one value per centerline point"],
    [distances[0] === 0, "centerline_distance must start at 0"],
    [increasesBelow(distances, length), "centerline_distance must increase and stay below the track length"],
    [increasesBelow(sampleDistances, length), "sample distances must increase and stay below the track length"],
  ];

  return checks.filter(([holds]) => !holds).map(([, problem]) => problem);
}

function increasesBelow(values: number[], limit: number): boolean {
  return values.every((value, index) => value < limit && (index === 0 || value > values[index - 1]));
}

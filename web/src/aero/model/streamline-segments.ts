import type { Streamline } from "../data/scene-types";

export const DASH_LENGTH = 0.42;
export const GAP_LENGTH = 0.2;
export const DASH_PERIOD = DASH_LENGTH + GAP_LENGTH;
export const MINIMUM_TRAVEL_RATIO = 0.15;

const PHASE_SPREAD = 0.618034;
const COORDINATES = 3;
const LINES_AT_FULL_OPACITY = 50;
const DENSEST_OPACITY = 0.9;
const FAINTEST_OPACITY = 0.35;

export type StreamlineSegments = {
  positions: Float32Array;
  ratios: Float32Array;
  travel: Float32Array;
};

export function lineOpacity(lineCount: number): number {
  return Math.min(DENSEST_OPACITY, Math.max(FAINTEST_OPACITY, Math.sqrt(LINES_AT_FULL_OPACITY / lineCount)));
}

export function buildStreamlineSegments(lines: Streamline[]): StreamlineSegments {
  const count = lines.reduce((total, line) => total + line.speed_ratio.length - 1, 0);
  const positions = new Float32Array(count * 2 * COORDINATES);
  const ratios = new Float32Array(count);
  const travel = new Float32Array(count * 2);
  let segment = 0;

  lines.forEach((line, lineIndex) => {
    let elapsed = ((lineIndex * PHASE_SPREAD) % 1) * DASH_PERIOD;

    for (let point = 0; point < line.speed_ratio.length - 1; point += 1) {
      const ends = line.points.slice(point * COORDINATES, (point + 2) * COORDINATES);
      const ratio = (line.speed_ratio[point] + line.speed_ratio[point + 1]) / 2;
      const length = Math.hypot(ends[3] - ends[0], ends[4] - ends[1], ends[5] - ends[2]);

      positions.set(ends, segment * 2 * COORDINATES);
      ratios[segment] = ratio;
      travel[segment * 2] = elapsed;
      elapsed += length / Math.max(ratio, MINIMUM_TRAVEL_RATIO);
      travel[segment * 2 + 1] = elapsed;
      segment += 1;
    }
  });

  return { positions, ratios, travel };
}

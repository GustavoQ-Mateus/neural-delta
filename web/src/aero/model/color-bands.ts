export const VELOCITY_BAND_EDGES = [0.6, 0.9, 1.1];

const PRESSURE_EDGE_MULTIPLES = [-2.5, -1.5, -0.5, 0.5, 1.5, 2.5];
const PRESSURE_BANDS_PER_SIDE = 3;
const NICE_STEPS = [1, 2, 5, 10];
const SMALLEST_PRESSURE_SPAN = 0.1;

export function bandIndex(value: number, edges: readonly number[]): number {
  const above = edges.findIndex((edge) => value < edge);

  return above === -1 ? edges.length : above;
}

export function pressureBandEdges(minimum: number, maximum: number): number[] {
  const span = Math.max(Math.abs(minimum), Math.abs(maximum), SMALLEST_PRESSURE_SPAN);
  const step = niceStep(span / PRESSURE_BANDS_PER_SIDE);

  return PRESSURE_EDGE_MULTIPLES.map((multiple) => multiple * step);
}

export function bandsInRange(edges: readonly number[], minimum: number, maximum: number): number[] {
  const first = bandIndex(minimum, edges);
  const last = bandIndex(maximum, edges);

  return Array.from({ length: last - first + 1 }, (_, offset) => first + offset);
}

export function openEndedBands(edges: readonly number[], bands: readonly number[]) {
  const last = bands.length - 1;

  return bands.map((band, position) => ({
    band,
    from: position === 0 && last > 0 ? undefined : edges[band - 1],
    to: position === last && last > 0 ? undefined : edges[band],
  }));
}

function niceStep(rough: number): number {
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const multiple = NICE_STEPS.find((step) => step * magnitude >= rough) ?? 10;

  return Number((multiple * magnitude).toPrecision(2));
}

import type { Point } from "../data/lap-types";

const SCALE_BAR_STEPS = [1, 2, 5];
const DECIMAL = 10;
const PATH_DECIMALS = 2;

export type Bounds = { minX: number; maxX: number; minY: number; maxY: number };
export type Size = { width: number; height: number };
export type Projection = { scale: number; toScreen: (point: Point) => Point; toWorld: (point: Point) => Point };

export function boundsOf(lines: Point[][]): Bounds {
  return lines.flat().reduce(
    ({ minX, maxX, minY, maxY }, [x, y]) => ({
      minX: Math.min(minX, x),
      maxX: Math.max(maxX, x),
      minY: Math.min(minY, y),
      maxY: Math.max(maxY, y),
    }),
    { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity },
  );
}

export function fitProjection({ minX, maxX, minY, maxY }: Bounds, size: Size, padding: number): Projection {
  const width = Math.max(1, size.width - 2 * padding);
  const height = Math.max(1, size.height - 2 * padding);
  const scale = Math.min(width / (maxX - minX || 1), height / (maxY - minY || 1));
  const left = (size.width - (maxX - minX) * scale) / 2;
  const top = (size.height - (maxY - minY) * scale) / 2;

  return {
    scale,
    toScreen: ([x, y]) => [left + (x - minX) * scale, top + (maxY - y) * scale],
    toWorld: ([screenX, screenY]) => [minX + (screenX - left) / scale, maxY - (screenY - top) / scale],
  };
}

export function svgPath(points: Point[], projection: Projection, closed: boolean): string {
  const commands = points.map((point, index) => {
    const [x, y] = projection.toScreen(point);

    return `${index === 0 ? "M" : "L"}${x.toFixed(PATH_DECIMALS)} ${y.toFixed(PATH_DECIMALS)}`;
  });

  return `${commands.join("")}${closed ? "Z" : ""}`;
}

export function scaleBarMeters(scale: number, maximumPixels: number): number {
  const maximumMeters = maximumPixels / scale;
  const magnitude = DECIMAL ** Math.floor(Math.log10(maximumMeters));
  const step = SCALE_BAR_STEPS.findLast((candidate) => candidate * magnitude <= maximumMeters) ?? 1;

  return step * magnitude;
}

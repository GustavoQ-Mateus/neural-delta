import { Box3, Vector3 } from "three";
import type { LoadedScene } from "../data/load-scene";
import { MODES } from "../data/scene-types";
import { ARROW_CLEARANCE, arrowLength } from "../model/arrow-layout";
import { boxCorners, type Bounds, type Point } from "../model/camera-framing";
import { largestForce } from "../model/force-curve";

const FLOOR_MARGIN = 0.3;
const FLOOR_DROP = 0.01;

export function measureScene({ scene, cars }: LoadedScene) {
  const car = MODES.reduce((box, mode) => box.union(new Box3().setFromObject(cars[mode])), new Box3());
  const flow = car.clone();
  MODES.forEach((mode) => {
    const { wake, streamlines } = scene.modes[mode];
    const { x_range: x, y_range: y, z } = wake;
    flow.expandByPoint(new Vector3(x[0], y[0], z)).expandByPoint(new Vector3(x[1], y[1], z));
    streamlines.lines.forEach(({ points }) => flow.union(new Box3().setFromArray(points)));
  });

  const floor = {
    width: flow.max.x - flow.min.x + FLOOR_MARGIN,
    length: flow.max.z - flow.min.z + FLOOR_MARGIN,
    position: [0, car.min.y - FLOOR_DROP, (flow.min.z + flow.max.z) / 2] as [number, number, number],
  };
  const forces = MODES.flatMap((mode) => scene.modes[mode].force_curve);
  const largest = largestForce(scene.modes);
  const longest = (values: number[]) => arrowLength(Math.max(...values.map(Math.abs)), largest);
  const middle = (car.min.x + car.max.x) / 2;
  const roof = car.max.y + ARROW_CLEARANCE;
  const floorArea = new Box3(
    new Vector3(-floor.width / 2, floor.position[1], floor.position[2] - floor.length / 2),
    new Vector3(floor.width / 2, floor.position[1], floor.position[2] + floor.length / 2),
  );
  const bounds = ({ min, max }: Box3): Bounds => ({ minimum: min.toArray(), maximum: max.toArray() });
  const framed: Point[] = [
    ...boxCorners(bounds(flow)),
    ...boxCorners(bounds(floorArea)),
    [middle, roof + longest(forces.map(({ downforce }) => downforce)), (car.min.z + car.max.z) / 2],
    [middle, roof, car.min.z - longest(forces.map(({ drag }) => drag))],
  ];

  return { car: bounds(car), framed, floor };
}

import { Box3, Vector3 } from "three";
import type { LoadedScene } from "../data/load-scene";
import { MODES } from "../data/scene-types";
import { LONGEST_ARROW } from "../model/arrow-layout";
import type { Bounds } from "../model/camera-framing";

const FLOOR_MARGIN = 1.2;
const FLOOR_DROP = 0.01;
const ARROW_HEADROOM = 0.6;

export function measureScene({ scene, cars }: LoadedScene) {
  const car = MODES.reduce((box, mode) => box.union(new Box3().setFromObject(cars[mode])), new Box3());
  const view = car.clone();
  MODES.forEach((mode) => {
    const { x_range: x, y_range: y, z } = scene.modes[mode].wake;
    view.expandByPoint(new Vector3(x[0], y[0], z)).expandByPoint(new Vector3(x[1], y[1], z));
  });
  view.expandByPoint(new Vector3(0, car.max.y + LONGEST_ARROW * ARROW_HEADROOM, (car.min.z + car.max.z) / 2));

  const length = view.max.z - view.min.z + FLOOR_MARGIN;
  const bounds = ({ min, max }: Box3): Bounds => ({ minimum: min.toArray(), maximum: max.toArray() });

  return {
    car: bounds(car),
    view: bounds(view),
    floor: {
      length,
      position: [0, car.min.y - FLOOR_DROP, (view.min.z + view.max.z) / 2] as [number, number, number],
    },
  };
}

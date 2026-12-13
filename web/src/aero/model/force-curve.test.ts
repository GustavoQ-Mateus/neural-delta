import { describe, expect, it } from "vitest";
import { interpolateForces, largestForce, speedRangeKmh, startingSpeedKmh } from "./force-curve";

const CURVE = [
  { speed: 0, downforce: 0, drag: 0 },
  { speed: 10, downforce: 100, drag: 40 },
  { speed: 20, downforce: 400, drag: 160 },
];

describe("interpolateForces", () => {
  it("speed on a point of the curve returns that point", () => {
    const forces = interpolateForces(CURVE, 10);

    expect(forces).toEqual({ downforce: 100, drag: 40 });
  });

  it("speed between two points returns the linear interpolation", () => {
    const forces = interpolateForces(CURVE, 15);

    expect(forces).toEqual({ downforce: 250, drag: 100 });
  });

  it("speed below the curve holds the first point", () => {
    const forces = interpolateForces(CURVE, -5);

    expect(forces).toEqual({ downforce: 0, drag: 0 });
  });

  it("speed above the curve holds the last point", () => {
    const forces = interpolateForces(CURVE, 90);

    expect(forces).toEqual({ downforce: 400, drag: 160 });
  });

  it("negative downforce is interpolated with its sign", () => {
    const lifting = [
      { speed: 0, downforce: 0, drag: 0 },
      { speed: 10, downforce: -100, drag: 40 },
    ];

    const forces = interpolateForces(lifting, 5);

    expect(forces).toEqual({ downforce: -50, drag: 20 });
  });
});

describe("speed control limits", () => {
  const curves = {
    CORNER_MODE: { force_curve: CURVE },
    STRAIGHT_MODE: { force_curve: [CURVE[0], { speed: 18, downforce: 900, drag: 90 }] },
  };

  it("range comes from the ends shared by the two curves, in whole km/h", () => {
    const range = speedRangeKmh(curves);

    expect(range).toEqual({ minimum: 0, maximum: 64 });
  });

  it("whole km/h at an end survives floating point conversion", () => {
    const from70 = [
      { speed: 70, downforce: 1, drag: 1 },
      { speed: 100, downforce: 2, drag: 2 },
    ];

    const range = speedRangeKmh({ CORNER_MODE: { force_curve: from70 }, STRAIGHT_MODE: { force_curve: from70 } });

    expect(range).toEqual({ minimum: 252, maximum: 360 });
  });

  it("starting speed is the reference speed of the CFD run", () => {
    const speed = startingSpeedKmh(15, { minimum: 0, maximum: 64 });

    expect(speed).toBe(54);
  });

  it("reference speed outside the curve is clamped to the range", () => {
    const speed = startingSpeedKmh(70, { minimum: 0, maximum: 64 });

    expect(speed).toBe(64);
  });

  it("largest force of both modes sets the arrow scale, ignoring the sign", () => {
    const largest = largestForce(curves);

    expect(largest).toBe(900);
  });
});

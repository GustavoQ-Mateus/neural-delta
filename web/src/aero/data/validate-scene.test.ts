import { describe, expect, it } from "vitest";
import { buildTestFixture } from "../fixtures/test-fixture-scene";
import type { AeroScene } from "./scene-types";
import { validateScene } from "./validate-scene";

const { scene } = buildTestFixture();

function broken(change: (copy: AeroScene) => void): AeroScene {
  const copy = structuredClone(scene);
  change(copy);

  return copy;
}

describe("validateScene", () => {
  it("test fixture is valid", () => {
    const validation = validateScene(scene);

    expect(validation).toEqual({ valid: true, scene });
  });

  it("test fixture is marked as test data and as illustration everywhere", () => {
    const origins = Object.values(scene.modes).flatMap((mode) => [
      mode.streamlines.origin,
      mode.pressure_map.origin,
      mode.wake.origin,
    ]);

    expect(scene.provenance.regulation_edition).toContain("TEST FIXTURE");
    expect(new Set(origins)).toEqual(new Set(["illustration"]));
  });

  it.each<[string, (copy: AeroScene) => void]>([
    ["a missing mode", (copy) => delete (copy.modes as Partial<AeroScene["modes"]>).STRAIGHT_MODE],
    ["a transition over 400 ms", (copy) => (copy.mode_transition_seconds = 0.5)],
    ["a path leaving the folder", (copy) => (copy.modes.CORNER_MODE.geometry.path = "../car.glb")],
    ["a date without the UTC form", (copy) => (copy.provenance.generated_at = "yesterday")],
    ["a streamline with a missing coordinate", (copy) => copy.modes.CORNER_MODE.streamlines.lines[0].points.pop()],
    ["a wake with a missing value", (copy) => copy.modes.CORNER_MODE.wake.speed_ratio.pop()],
    ["a wake range that does not increase", (copy) => (copy.modes.CORNER_MODE.wake.x_range = [1, 1])],
    ["a pressure range upside down", (copy) => (copy.modes.CORNER_MODE.pressure_map.minimum = 9)],
    ["an unsorted force curve", (copy) => copy.modes.CORNER_MODE.force_curve.reverse()],
  ])("scene with %s is rejected with the problem named", (_, change) => {
    const validation = validateScene(broken(change));

    expect(validation.valid).toBe(false);
    expect(validation.valid ? [] : validation.problems).not.toHaveLength(0);
  });

  it.each([null, 3, "scene", [], {}])("value %o is rejected", (value) => {
    expect(validateScene(value).valid).toBe(false);
  });
});
